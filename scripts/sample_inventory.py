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
        {'make':'Honda','model':'Accord Hybrid EX-L','year':2022,'price':2410000,'mileage':43000,
         'body_style':'sedan','fuel_type':'hybrid','drivetrain':'fwd','seats':5,
         'mpg_combined':47,'epa_vehicle_id':44568,'features':['Heated front seats']},
        {'make':'Toyota','model':'Highlander XLE AWD','year':2021,'price':2650000,'mileage':38000,
         'body_style':'suv','fuel_type':'gasoline','drivetrain':'awd','seats':7,'mpg_combined':23,'epa_vehicle_id':43137,'features':['Third row']},
        {'make':'Honda','model':'Civic Hatchback EX','year':2020,'price':1890000,'mileage':58000,
         'body_style':'hatchback','fuel_type':'gasoline','drivetrain':'fwd','seats':5,
         'mpg_combined':34,'epa_vehicle_id':41748,'features':['Heated front seats']},
        {'make':'Subaru','model':'Outback Premium','year':2022,'price':2490000,'mileage':46000,
         'body_style':'wagon','fuel_type':'gasoline','drivetrain':'awd','seats':5,'mpg_combined':29,'epa_vehicle_id':43865,'features':['Roof rails']},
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


def refresh_sample_specs(c, business_id, lid, actor, facts, old_facts):
    """Refresh an untouched canonical sample created with earlier seed values."""
    previous = execute(c, '''SELECT facts, description, published, revision FROM listings
        WHERE id=%s AND business_id=%s AND revision IN (1,2)
          AND approved_revision=revision AND published_revision=revision''', (lid, business_id)).fetchone()
    if not previous or previous['description'] != SAMPLE_NOTICE:
        return False
    draft = json.loads(previous['facts'])
    draft_values = {key: value for key, value in draft.items() if value is not None}
    expected = {**old_facts, 'synthetic': True, 'transmission': 'automatic', 'availability': 'available'}
    expected.setdefault('features', [])
    if draft_values != expected or json.loads(previous['published']) != {'facts': draft, 'description': SAMPLE_NOTICE}:
        return False
    revised = json.dumps({**draft, **facts})
    snapshot = json.dumps({'facts': json.loads(revised), 'description': SAMPLE_NOTICE})
    next_revision = previous['revision'] + 1
    row = execute(c, '''UPDATE listings SET facts=%s,published=%s,revision=%s,approved_revision=%s,
        published_revision=%s,approved_by=%s
        WHERE id=%s AND business_id=%s AND revision=%s AND approved_revision=revision
          AND published_revision=revision AND facts=%s AND published=%s AND description=%s RETURNING id''',
        (revised, snapshot, next_revision, next_revision, next_revision, actor, lid, business_id,
         previous['revision'], previous['facts'], previous['published'], SAMPLE_NOTICE)).fetchone()
    if not row:
        return False
    execute(c, 'INSERT INTO audit_events VALUES(%s,%s,%s,%s,%s,%s,%s)',
            (str(uuid.uuid4()), business_id, actor, lid, next_revision, 'synthetic_refresh', now()))
    return True
