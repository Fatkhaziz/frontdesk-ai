"""Runtime public configuration; database and provider secrets never leave backend."""
import os
import re


DEFAULT_PUBLIC_QUOTAS = {
    'ai': ((60, 4), (3600, 8), (86400, 24)),
    'inquiry': ((60, 5), (3600, 20)),
}
PUBLIC_QUOTA_SETTINGS = {
    ('ai', 60): ('FRONTDESK_CHAT_PER_MINUTE', 120),
    ('ai', 3600): ('FRONTDESK_CHAT_PER_HOUR', 2000),
    ('ai', 86400): ('FRONTDESK_CHAT_PER_DAY', 10000),
    ('inquiry', 60): ('FRONTDESK_INQUIRIES_PER_MINUTE', 60),
    ('inquiry', 3600): ('FRONTDESK_INQUIRIES_PER_HOUR', 1000),
}


def public_quota_settings(defaults=None):
    """Server-only fixed-window quotas; zero/unlimited and public overrides do not exist.

    The internal defaults argument supports isolated contract-test policies.
    Runtime callers use the production windows, which cannot be removed by env.
    This function never reads or writes spending settings or database records.
    """
    result = {}
    for operation, windows in (DEFAULT_PUBLIC_QUOTAS if defaults is None else defaults).items():
        configured = []
        for seconds, default in windows:
            name, maximum = PUBLIC_QUOTA_SETTINGS[operation, seconds]
            raw = os.getenv(name)
            if raw is None:
                value = default
            else:
                # Bound the representation before int() and never echo its contents.
                if not re.fullmatch(r'[0-9]{1,5}', raw) or not 1 <= int(raw) <= maximum:
                    raise RuntimeError(f'{name} must be an integer from 1 to {maximum}')
                value = int(raw)
            configured.append((seconds, value))
        if any(left[1] > right[1] for left, right in zip(configured, configured[1:])):
            raise RuntimeError(f'Public {operation} quotas must not decrease for longer windows')
        result[operation] = tuple(configured)
    return result


def question_mode():
    mode = os.getenv('QUESTION_MODE', 'demo')
    if mode not in ('demo', 'ai'):
        raise RuntimeError('QUESTION_MODE must be demo or ai')
    return mode


def ai_enabled():
    enabled = os.getenv('DRAFT_AI_ENABLED', '1' if question_mode() == 'ai' else '0') == '1'
    return enabled and bool(os.getenv('XAI_API_KEY') and os.getenv('XAI_MODEL'))


def supabase_config():
    url = os.getenv('SUPABASE_URL') or os.getenv('VITE_SUPABASE_URL', '')
    key = os.getenv('SUPABASE_PUBLISHABLE_KEY') or os.getenv('VITE_SUPABASE_PUBLISHABLE_KEY', '')
    # A service-role JWT or a new secret key must never be sent to a browser.
    if key.startswith('sb_secret_'):
        raise RuntimeError('Use a Supabase publishable key, not a secret key')
    if key.count('.') == 2:
        import base64
        import json
        try:
            payload = key.split('.')[1]
            role = json.loads(base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4))).get('role')
        except (ValueError, TypeError, UnicodeError):
            raise RuntimeError('Invalid public Supabase key') from None
        if role != 'anon':
            raise RuntimeError('Only an anon or publishable Supabase key may be public')
    return url.rstrip('/'), key


def database_options(project_root=None):
    """Resolve a relocated project CA without editing secrets or weakening TLS.

    An existing configured CA always wins. Only a missing path whose basename
    exists in this checkout's .certs directory may relocate; invalid PEM fails.
    The connection URL and certificate contents are never returned to clients.
    """
    from pathlib import Path
    import ssl
    from psycopg.conninfo import conninfo_to_dict
    options = conninfo_to_dict(os.getenv('DATABASE_URL', ''))
    configured = options.get('sslrootcert')
    if configured and not Path(configured).is_file():
        root = Path(project_root) if project_root else Path(__file__).resolve().parent.parent
        directory = (root / '.certs').resolve()
        candidate = directory / Path(configured).name
        if candidate.is_file() and candidate.resolve().parent == directory:
            ssl.create_default_context(cafile=str(candidate))
            options['sslrootcert'] = str(candidate)
    return options
