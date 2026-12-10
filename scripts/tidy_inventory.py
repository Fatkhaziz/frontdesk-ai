"""Fill established sample vehicle specs and unpublish duplicate sample rows."""
import argparse
import json
import uuid

from backend.ai import now
from backend.db import connect, execute
from backend.main import Facts
from backend.vehicle_specs import model_names
from scripts.sample_inventory import PRIMARY_BUSINESS_ID, SAMPLE_NOTICE
from scripts.seed_second_dealership import BUSINESS_ID

# These signatures identify the original course examples. The model and trim
# are explicit here because the sample vehicles have no actual VIN to decode.
LEGACY = {
    ('toyota', 'camry', 2022, 2350000, 42000): {
        'model': 'Camry LE', 'seats': 5, 'body_style': 'sedan', 'fuel_type': 'gasoline',
        'drivetrain': 'fwd', 'transmission': 'automatic', 'mpg_combined': 32, 'epa_vehicle_id': 44348,
    },
    ('toyota', 'rav4', 2020, 2150000, 22000): {
        'model': 'RAV4 XLE FWD', 'seats': 5, 'body_style': 'suv', 'fuel_type': 'gasoline',
        'drivetrain': 'fwd', 'transmission': 'automatic', 'mpg_combined': 30, 'epa_vehicle_id': 42182,
    },
}


def sample_signature(facts):
    return (facts['make'].casefold(), facts['model'].casefold(), facts['year'], facts['price'], facts['mileage'])


def duplicate_key(facts):
    return (facts['year'], facts['make'].casefold(), model_names(facts['model'])[-1].casefold(),
            facts['price'], facts['mileage'])


def tidy():
    filled = unpublished = 0
    with connect() as connection:
        for business in (PRIMARY_BUSINESS_ID, BUSINESS_ID):
            owner = execute(connection, "SELECT subject FROM memberships WHERE business_id=%s AND role='owner' AND active=TRUE ORDER BY subject LIMIT 1", (business,)).fetchone()
            if not owner:
                continue
            rows = execute(connection, 'SELECT * FROM listings WHERE business_id=%s AND published IS NOT NULL', (business,)).fetchall()
            groups = {}
            for row in rows:
                draft_facts = json.loads(row['facts'])
                snapshot = json.loads(row['published'])
                facts = snapshot['facts']
                synchronized = (row['revision'] == row['published_revision'] and row['approved_revision'] == row['revision']
                                and snapshot == {'facts': draft_facts, 'description': row['description']})
                signature = sample_signature(facts)
                legacy_description = f"{facts['year']} {facts['make']} {facts['model']} with {facts['mileage']:,} miles. Available for ${facts['price']/100:,.0f} USD."
                legacy = signature in LEGACY and snapshot['description'] in (legacy_description, SAMPLE_NOTICE)
                if not facts.get('synthetic') and signature not in LEGACY:
                    continue
                if legacy and synchronized and not facts.get('epa_vehicle_id'):
                    facts = Facts.model_validate({**facts, **LEGACY[signature], 'synthetic': True}).model_dump()
                    revision = row['revision'] + 1
                    updated = execute(connection, '''UPDATE listings SET facts=%s,description=%s,published=%s,revision=%s,
                        published_revision=%s,approved_revision=%s,approved_by=%s
                        WHERE id=%s AND business_id=%s AND revision=%s AND published=%s RETURNING id''',
                        (json.dumps(facts), SAMPLE_NOTICE, json.dumps({'facts': facts, 'description': SAMPLE_NOTICE}),
                         revision, revision, revision, owner['subject'], row['id'], business, row['revision'], row['published'])).fetchone()
                    if not updated:
                        continue
                    execute(connection, 'INSERT INTO audit_events VALUES(%s,%s,%s,%s,%s,%s,%s)',
                            (str(uuid.uuid4()), business, owner['subject'], row['id'], revision, 'synthetic_refresh', now()))
                    row = dict(row, revision=revision)
                    filled += 1
                groups.setdefault(duplicate_key(facts), []).append((row, facts))
            for matches in groups.values():
                matches.sort(key=lambda item: (-sum(value is not None and value != [] for value in item[1].values()), item[0]['id']))
                for row, _ in matches[1:]:
                    updated = execute(connection, '''UPDATE listings SET published=NULL,published_revision=NULL
                        WHERE id=%s AND business_id=%s AND revision=%s RETURNING id''',
                        (row['id'], business, row['revision'])).fetchone()
                    if updated:
                        execute(connection, 'INSERT INTO audit_events VALUES(%s,%s,%s,%s,%s,%s,%s)',
                                (str(uuid.uuid4()), business, owner['subject'], row['id'], row['revision'], 'unpublish_duplicate_sample', now()))
                        unpublished += 1
    return {'filled': filled, 'unpublished_duplicates': unpublished}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm-synthetic', action='store_true', required=True)
    parser.parse_args()
    print(tidy())
