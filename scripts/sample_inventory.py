"""Sample inventory profiles and a guarded refresh for application-seeded rows."""
import json
import uuid

from backend.ai import now
from backend.db import execute

SAMPLE_NOTICE = 'Sample listing. Price and mileage are illustrative.'
PRIMARY_BUSINESS_ID = 'demo-dealer'
PRIMARY_BUSINESS_NAME = 'Lakefront Motors'
PRIMARY_LEGACY_MODELS = ('City Hybrid', 'Family SUV', 'Compact Hatch', 'Utility AWD')
PRIMARY_LEGACY_DESCRIPTION = 'Fictional showcase vehicle. Specifications and price are illustrative, not a real sale offer.'


def example_vehicles():
    # Prices and odometer readings describe examples, not sale offers.
    vehicles = [
        {'make':'Honda','model':'Accord Hybrid EX-L','year':2022,'price':2350000,'mileage':42000,
         'body_style':'sedan','fuel_type':'hybrid','drivetrain':'fwd','seats':5,
         'mpg_combined':47,'features':['Heated front seats']},
        {'make':'Toyota','model':'Highlander XLE AWD','year':2021,'price':2650000,'mileage':38000,
         'body_style':'suv','fuel_type':'gasoline','drivetrain':'awd','seats':7,'features':['Third row']},
        {'make':'Honda','model':'Civic Hatchback EX','year':2020,'price':1890000,'mileage':58000,
         'body_style':'hatchback','fuel_type':'gasoline','drivetrain':'fwd','seats':5,
         'mpg_combined':34,'features':['Heated front seats']},
        {'make':'Subaru','model':'Outback Premium','year':2022,'price':2490000,'mileage':46000,
         'body_style':'wagon','fuel_type':'gasoline','drivetrain':'awd','seats':5,'features':['Roof rails']},
    ]
    return [{**vehicle, 'synthetic': True, 'transmission': 'automatic'} for vehicle in vehicles]


def primary_listing_id(business_id, index):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'frontdesk-showcase-v1:{business_id}:{index}'))


def save_sample_listing(c, business_id, lid, actor, raw_facts, legacy_identity, legacy_description, *, create):
    from backend.main import Facts

    facts = Facts.model_validate({**raw_facts, 'synthetic': True, 'transmission': 'automatic'}).model_dump()
    new_snapshot = json.dumps({'facts': facts, 'description': SAMPLE_NOTICE})
    new_facts = json.dumps(facts)
    revision, action = 1, 'synthetic_seed'
    row = None
    if create:
        row = execute(c, '''INSERT INTO listings
            (id,business_id,revision,facts,description,approved_revision,approved_by,published,published_revision)
            VALUES(%s,%s,1,%s,%s,1,%s,%s,1) ON CONFLICT(id) DO NOTHING RETURNING id''',
            (lid, business_id, new_facts, SAMPLE_NOTICE, actor, new_snapshot)).fetchone()
    if not row:
        previous = execute(c, '''SELECT facts, description, published FROM listings
            WHERE id=%s AND business_id=%s AND revision=1 AND published_revision=1 AND approved_revision=1''',
            (lid, business_id)).fetchone()
        if not previous or previous['description'] != legacy_description:
            return None
        old_facts = json.loads(previous['facts'])
        if ((old_facts.get('make'), old_facts.get('model')) != legacy_identity
                or old_facts.get('synthetic') is not True
                or json.loads(previous['published']) != {'facts': old_facts, 'description': legacy_description}):
            return None
        revision, action = 2, 'synthetic_refresh'
        row = execute(c, '''UPDATE listings SET facts=%s,description=%s,published=%s,
            revision=2,approved_revision=2,published_revision=2,approved_by=%s
            WHERE id=%s AND business_id=%s AND revision=1 AND approved_revision=1 AND published_revision=1
              AND facts=%s AND description=%s AND published=%s RETURNING id''',
            (new_facts, SAMPLE_NOTICE, new_snapshot, actor, lid, business_id,
             previous['facts'], previous['description'], previous['published'])).fetchone()
    if not row:
        return None
    execute(c, 'INSERT INTO audit_events VALUES(%s,%s,%s,%s,%s,%s,%s)',
            (str(uuid.uuid4()), business_id, actor, lid, revision, action, now()))
    return action
