"""Add a fictional second showroom using the existing database schema."""
import argparse
import json
import uuid

from backend.ai import now
from backend.db import connect, execute


BUSINESS_ID = 'frontdesk-demo-ridgeway'
NAME = 'Ridgeway Auto Demo'
ACTOR = 'synthetic-showcase'


def seed():
    from backend.main import Facts

    vehicles = [
        Facts(make='Demo', model='Ridgeway City EV', year=2023, price=2180000,
              mileage=29000, seats=5, body_style='hatchback', fuel_type='electric',
              drivetrain='fwd', transmission='automatic', synthetic=True),
        Facts(make='Demo', model='Ridgeway Trail AWD', year=2022, price=2840000,
              mileage=36000, seats=7, body_style='suv', fuel_type='gasoline',
              drivetrain='awd', transmission='automatic', mpg_combined=24, synthetic=True),
    ]
    cards = json.dumps([{
        'id': 'ridgeway-demo-inventory',
        'question': 'Are these vehicles available for purchase?',
        'status': 'approved',
        'answer': 'Ridgeway Auto Demo uses fictional vehicle records for a class demonstration.',
        'source_note': 'Synthetic showcase data',
    }])
    description = 'Fictional showcase vehicle. The specifications and price are illustrative.'
    with connect() as c:
        created = execute(c, 'INSERT INTO businesses(id,name) VALUES(%s,%s) ON CONFLICT(id) DO NOTHING RETURNING id',
                          (BUSINESS_ID, NAME)).fetchone()
        if not created:
            existing = execute(c, 'SELECT name FROM businesses WHERE id=%s', (BUSINESS_ID,)).fetchone()
            if not existing or existing['name'] != NAME:
                raise RuntimeError('The reserved demo business ID belongs to another record.')
            return False
        for vehicle in vehicles:
            lid = str(uuid.uuid5(uuid.NAMESPACE_URL, f'frontdesk:{BUSINESS_ID}:{vehicle.model}'))
            facts = vehicle.model_dump()
            published = json.dumps({'facts': facts, 'description': description})
            execute(c, '''INSERT INTO listings
                (id,business_id,revision,facts,description,approved_revision,approved_by,published,published_revision)
                VALUES(%s,%s,1,%s,%s,1,%s,%s,1)''',
                (lid, BUSINESS_ID, json.dumps(facts), description, ACTOR, published))
            execute(c, 'INSERT INTO audit_events VALUES(%s,%s,%s,%s,1,%s,%s)',
                    (str(uuid.uuid4()), BUSINESS_ID, ACTOR, lid, 'synthetic_seed', now()))
        execute(c, '''INSERT INTO dealer_knowledge
            (business_id,revision,cards,published,published_revision,approved_by)
            VALUES(%s,1,%s,%s,1,%s)''', (BUSINESS_ID, cards, cards, ACTOR))
        execute(c, 'INSERT INTO knowledge_events VALUES(%s,%s,%s,1,%s,%s)',
                (str(uuid.uuid4()), BUSINESS_ID, ACTOR, 'publish', now()))
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm-synthetic', action='store_true', required=True)
    parser.parse_args()
    print(f'Added {NAME} with two fictional vehicles.' if seed() else f'{NAME} already exists.')
