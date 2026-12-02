"""Grant an existing, confirmed Supabase Auth user access to Ridgeway Auto."""
import argparse

from backend.db import connect, execute
from scripts.seed_second_dealership import BUSINESS_ID, NAME


def link(email):
    with connect() as c:
        business = execute(c, 'SELECT id FROM businesses WHERE id=%s AND name=%s', (BUSINESS_ID, NAME)).fetchone()
        if not business:
            raise RuntimeError('Start the app with --with-second-dealership to set up Ridgeway Auto first.')
        users = execute(c, '''SELECT id FROM auth.users
            WHERE lower(email)=lower(%s) AND email_confirmed_at IS NOT NULL''', (email,)).fetchall()
        if len(users) != 1:
            raise RuntimeError('Create and confirm exactly one Supabase Auth user with this email first.')
        subject = str(users[0]['id'])
        execute(c, '''INSERT INTO memberships(subject,business_id,role,active)
            VALUES(%s,%s,'owner',TRUE) ON CONFLICT(subject) DO NOTHING''', (subject, BUSINESS_ID))
        member = execute(c, 'SELECT business_id,role,active FROM memberships WHERE subject=%s', (subject,)).fetchone()
        if (member['business_id'], member['role'], member['active']) != (BUSINESS_ID, 'owner', True):
            raise RuntimeError('This account already has a different membership. Use a dedicated Ridgeway user.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--email', required=True)
    args = parser.parse_args()
    try:
        link(args.email.strip())
    except RuntimeError as exc:
        parser.exit(1, str(exc) + '\n')
    print('Ridgeway Auto operator access is ready. Sign in with the password you set in Supabase.')


if __name__ == '__main__':
    main()
