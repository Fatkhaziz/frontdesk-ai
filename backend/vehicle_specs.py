"""Owner-reviewed EPA fuel economy lookup."""
import html
import json
import re
from datetime import datetime
from functools import lru_cache
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ValidationError, model_validator

BASE = 'https://www.fueleconomy.gov/ws/rest/vehicle'



class CatalogPhoto(BaseModel):
    image_url: str = Field(max_length=2000)
    source_url: str = Field(max_length=2000)
    author: str = Field(min_length=1, max_length=180)
    license: str = Field(min_length=1, max_length=50)
    license_url: str = Field(max_length=2000)

    @model_validator(mode='after')
    def verified_hosts(self):
        for value, hosts in [
            (self.image_url, {'upload.wikimedia.org', 'thumb.wikimedia.org'}),
            (self.source_url, {'commons.wikimedia.org'}),
            (self.license_url, {'creativecommons.org'}),
        ]:
            url = urlsplit(value)
            if url.scheme != 'https' or url.hostname not in hosts or url.username or url.password:
                raise ValueError('Invalid Wikimedia photo attribution.')
        return self


def comparable(text):
    return ' '.join(re.findall(r'[a-z0-9]+', text.casefold()))


@lru_cache(maxsize=256)
def lookup_photo(year, make, model):
    name = f'{year} {make} {model}'
    title = comparable(name)
    headers = {'User-Agent': 'FrontDeskAI/1.0 (https://github.com/Fatkhaziz/frontdesk-ai)'}
    params = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': 6,
              'gsrlimit': 8, 'gsrsearch': '"' + name.replace('"', '') + '" filetype:bitmap',
              'prop': 'imageinfo', 'iiprop': 'url|extmetadata|mime', 'iiurlwidth': 640}
    try:
        payload = get_json('https://commons.wikimedia.org/w/api.php', params, headers, timeout=2.5)
        pages = payload.get('query', {}).get('pages', {})
    except (OSError, ValueError, AttributeError):
        # Raising keeps a temporary network failure out of the cache.
        raise HTTPException(503, 'Catalog photo lookup is temporarily unavailable.') from None
    if not isinstance(pages, dict):
        return None
    for page in pages.values():
        filename = comparable(page.get('title', '')[5:])
        if not filename.startswith(title + ' ') or re.search(r'\b(?:rear|interior|engine|logo|wheel|dashboard)\b', filename):
            continue
        for asset in page.get('imageinfo', []):
            if asset.get('mime') not in ('image/jpeg', 'image/png', 'image/webp'):
                continue
            info = asset.get('extmetadata', {})
            license_name = info.get('LicenseShortName', {}).get('value', '')
            if not re.fullmatch(r'CC (?:BY(?:-SA)? [34]\.0|0)', license_name):
                continue
            artist = html.unescape(re.sub(r'<[^>]+>', '', info.get('Artist', {}).get('value', ''))).strip()
            try:
                return CatalogPhoto(image_url=asset.get('thumburl'), source_url=asset.get('descriptionurl'),
                                    license=license_name, license_url=info.get('LicenseUrl', {}).get('value'),
                                    author=artist)
            except ValidationError:
                continue
    return None


def get_json(url, params, headers, *, timeout):
    if params:
        url += '?' + urlencode(params)
    with urlopen(Request(url, headers=headers), timeout=timeout) as response:
        return json.load(response)


def epa_get(path, params=None):
    try:
        return get_json(BASE + path, params, {'Accept': 'application/json'}, timeout=5)
    except (OSError, ValueError) as exc:
        raise HTTPException(503, 'FuelEconomy.gov is temporarily unavailable. You can enter documented specs manually.') from exc

def menu(path, params):
    return menu_items(path, tuple(sorted(params.items())))


@lru_cache(maxsize=512)
def menu_items(path, pairs):
    result = epa_get('/menu/' + path, dict(pairs))
    items = result.get('menuItem', []) if isinstance(result, dict) else []
    return [items] if isinstance(items, dict) else items if isinstance(items, list) else []


def create_router(identity):
    router = APIRouter(prefix='/api/vehicle-specs', dependencies=[Depends(identity)])

    @router.get('/makes')
    def makes(year: int = Query(ge=1984, le=datetime.now().year + 1)):
        return menu('make', {'year': year})

    @router.get('/models')
    def models(year: int = Query(ge=1984, le=datetime.now().year + 1),
               make: str = Query(min_length=1, max_length=80)):
        return menu('model', {'year': year, 'make': make})

    @router.get('/options')
    def options(year: int = Query(ge=1984, le=datetime.now().year + 1),
                make: str = Query(min_length=1, max_length=80),
                model: str = Query(min_length=1, max_length=80)):
        return [{'id': int(item['value']), 'label': item['text']}
                for item in menu('options', {'year': year, 'make': make, 'model': model})]

    @router.get('/photo')
    def photo(year: int = Query(ge=1984, le=datetime.now().year + 1),
              make: str = Query(min_length=1, max_length=80),
              model: str = Query(min_length=1, max_length=80)):
        return lookup_photo(year, make, model)

    @router.get('/{vehicle_id}')
    def specs(vehicle_id: int):
        if vehicle_id < 1:
            raise HTTPException(404, 'EPA vehicle configuration not found.')
        row = epa_get('/' + str(vehicle_id))
        if not isinstance(row, dict) or str(row.get('id')) != str(vehicle_id):
            raise HTTPException(502, 'FuelEconomy.gov did not return the selected configuration.')
        fuel = row.get('fuelType1')
        electric = fuel == 'Electricity'
        plug_in = not electric and row.get('fuelType2') == 'Electricity'
        if fuel not in ('Regular Gasoline', 'Premium Gasoline', 'Midgrade Gasoline', 'Diesel', 'Electricity'):
            raise HTTPException(422, 'Enter the documented fuel economy for this fuel type manually.')
        drivetrain = {'Front-Wheel Drive':'fwd', 'Rear-Wheel Drive':'rwd',
                      'All-Wheel Drive':'awd', '4-Wheel Drive':'4wd',
                      'Part-time 4-Wheel Drive':'4wd'}.get(row.get('drive'))
        combined = row.get('comb08')
        secondary = row.get('combA08') if plug_in else None
        def positive(value):
            try:
                value = float(value)
                return value if 0 < value <= 250 else None
            except (TypeError, ValueError):
                return None
        return {'epa_vehicle_id': vehicle_id, 'catalog_year': int(row['year']),
                'catalog_make': row['make'], 'catalog_model': row['model'],
                'mpg_combined': None if electric else positive(combined),
                'mpge_combined': positive(combined if electric else secondary),
                'fuel_type': ('electric' if electric else 'plug_in_hybrid' if plug_in
                              else 'diesel' if fuel == 'Diesel' else 'hybrid'
                              if row.get('atvType') == 'Hybrid' else 'gasoline'),
                'drivetrain': drivetrain,
                'transmission': ('manual' if str(row.get('trany', '')).startswith('Manual') else
                                 'automatic' if str(row.get('trany', '')).startswith('Automatic') else None)}

    return router
