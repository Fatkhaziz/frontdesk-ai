"""Seed published examples or refresh the original untouched sample listings.

Run only with --confirm-synthetic. Requires an existing active owner. This is not
an interview or approval of actual business policies; knowledge starts private.
"""
import argparse
from backend.db import connect, execute
from scripts.sample_inventory import (
    PRIMARY_BUSINESS_ID, PRIMARY_BUSINESS_NAME, PRIMARY_LEGACY_DESCRIPTION,
    PRIMARY_LEGACY_MODELS, example_vehicles, primary_listing_id, refresh_sample_specs, save_sample_listing,
)


def seed(business_id=None, *, refresh_existing=False):
    if refresh_existing:
        business_id = business_id or PRIMARY_BUSINESS_ID
    with connect() as c:
        sql = "SELECT subject,business_id FROM memberships WHERE active=TRUE AND role='owner'"
        args=()
        if business_id:
            sql+=' AND business_id=%s';args=(business_id,)
        owners=execute(c,sql,args).fetchall()
        businesses={r['business_id'] for r in owners}
        if not businesses and refresh_existing:
            return None
        if len(businesses) != 1:
            raise RuntimeError('Choose one existing owner business with --business-id.')
        business = next(iter(businesses))
        actor = sorted(owner['subject'] for owner in owners)[0]
        added = refreshed = 0
        if business == PRIMARY_BUSINESS_ID:
            execute(c, 'UPDATE businesses SET name=%s WHERE id=%s AND name=%s',
                    (PRIMARY_BUSINESS_NAME, business, 'Demo Motors'))
        for index, facts in enumerate(example_vehicles()):
            action = save_sample_listing(
                c, business, primary_listing_id(business, index), actor, facts,
                ('Showcase', PRIMARY_LEGACY_MODELS[index]), PRIMARY_LEGACY_DESCRIPTION,
                create=not refresh_existing,
            )
            if not action and refresh_existing:
                old = {key: value for key, value in facts.items() if key != 'epa_vehicle_id'}
                if index == 0:
                    old.update(price=2350000, mileage=42000)
                if index in (1, 3):
                    old.pop('mpg_combined')
                if refresh_sample_specs(c, business, primary_listing_id(business, index), actor, facts, old):
                    action = 'synthetic_refresh'
            added += action == 'synthetic_seed'
            refreshed += action == 'synthetic_refresh'
    print(f'Added {added} and refreshed {refreshed} sample listings.')
    print('Customer page: http://127.0.0.1:8000/shop/'+business)
    return business


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--business-id');p.add_argument('--confirm-synthetic',action='store_true',required=True)
    p.add_argument('--refresh-existing', action='store_true')
    args=p.parse_args()
    try:seed(args.business_id, refresh_existing=args.refresh_existing)
    except Exception as e:
        print('Example setup stopped ('+type(e).__name__+'). Choose a single existing owner business and check migration state privately.')
        raise SystemExit(1) from None
