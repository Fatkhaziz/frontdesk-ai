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


def model_names(model):
    """Translate catalog configuration suffixes into searchable model names."""
    name = re.sub(r'\b(?:AWD|FWD|RWD|4WD|2WD|4x4|4x2)\b', '', model, flags=re.I)
    name = re.sub(r'\b(?:2Dr|4Dr|5Dr)\b', '', name, flags=re.I)
    name = re.sub(r'\s+', ' ', name).strip()
    names = [name]
    # Retail trim levels follow the model. Keep model-defining words such as
    # Hybrid, EV, Sport and numerals so a different car is never substituted.
    base = re.split(r'\s+(?:LE|SE|XLE|XSE|EX|EX-L|LX|SX|LXS|SEL|SXT|Limited|Premium|Touring|LT|LTZ|1LT|2LT|XLT|Lariat|Platinum|Prestige|Titanium)(?:\s|/|$)', name, maxsplit=1, flags=re.I)[0]
    if base and base != name:
        names.append(base)
    bodyless = re.sub(r'\s+Coupe$', '', names[-1], flags=re.I)
    if bodyless and bodyless != names[-1]:
        names.append(bodyless)
    return list(dict.fromkeys(value for value in names if value))


@lru_cache(maxsize=256)
def lookup_photo(year, make, model):
    headers = {'User-Agent': 'FrontDeskAI/1.0 (https://github.com/Fatkhaziz/frontdesk-ai)'}
    names = model_names(model)
    if not names:
        return None
    search = f'{year} {make} {names[-1]} filetype:bitmap'
    params = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': 6,
              'gsrlimit': 15, 'gsrsearch': search,
              'prop': 'imageinfo', 'iiprop': 'url|extmetadata|mime', 'iiurlwidth': 960}
    try:
        payload = get_json('https://commons.wikimedia.org/w/api.php', params, headers, timeout=5)
        pages = payload.get('query', {}).get('pages', {})
    except (OSError, ValueError, AttributeError):
        raise HTTPException(503, 'Catalog photo lookup is temporarily unavailable.') from None
    if not isinstance(pages, dict):
        return None
    expected = [comparable(f'{make} {name}') for name in names]
    candidates = []
    for page in pages.values():
        filename = comparable(page.get('title', '')[5:])
        year_before_make = re.search(r'\b' + str(year) + r'\s+' + re.escape(comparable(make)) + r'\b', filename)
        year_after_model = any(re.search(r'\b' + re.escape(name) + r'\s+' + str(year) + r'\b', filename) for name in expected)
        if not year_before_make and not year_after_model:
            continue
        if not any(re.search(r'\b' + re.escape(name) + r'\b', filename) for name in expected):
            continue
        if re.search(r'\b(?:rear|interior|engine|logo|wheel|dashboard|crash|wreck|damaged|toy|scale|diecast|tuned)\b', filename):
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
                photo = CatalogPhoto(image_url=asset.get('thumburl'), source_url=asset.get('descriptionurl'),
                                     license=license_name, license_url=info.get('LicenseUrl', {}).get('value'),
                                     author=artist)
            except ValidationError:
                continue
            # Front and three-quarter views provide a clearer inventory card.
            rank = (not bool(re.search(r'\bfront\b', filename)),
                    not bool(re.search(r'\b(?:left|right|quarter)\b', filename)),
                    page.get('index', 1000))
            candidates.append((rank, photo))
    return min(candidates, key=lambda candidate: candidate[0])[1] if candidates else None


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
