"""Shared, atomic anonymous quotas. Never trust a browser's forwarded-IP header.

The ASGI server must accept proxy headers only from its trusted reverse proxy.
Limits apply across businesses and workers; changing a UUID or cookie cannot
reset them. No raw IP, customer text or contact is retained in the buckets.
"""
import hashlib
import time

from fastapi import HTTPException, Request
from .db import connect, execute
from .config import DEFAULT_PUBLIC_QUOTAS, public_quota_settings

POLICIES = dict(DEFAULT_PUBLIC_QUOTAS)


def public_rate_limit(request: Request):
    policies = public_quota_settings(POLICIES)
    operation = 'inquiry' if request.url.path.endswith('/inquiries') else 'ai'
    visitor = hashlib.sha256(('frontdesk-public:' + (request.client.host if request.client else 'unknown')).encode()).hexdigest()
    current = int(time.time())
    rejected = None
    with connect() as c:
        execute(c, 'DELETE FROM public_request_limits WHERE expires_at<=%s', (current,))
        for seconds, maximum in policies[operation]:
            start = current // seconds * seconds
            row = execute(c, '''INSERT INTO public_request_limits
                (visitor_hash,operation,window_seconds,window_start,requests,expires_at)
                VALUES(%s,%s,%s,%s,1,%s)
                ON CONFLICT(visitor_hash,operation,window_seconds,window_start)
                DO UPDATE SET requests=public_request_limits.requests+1
                WHERE public_request_limits.requests<%s RETURNING requests''',
                (visitor, operation, seconds, start, start + seconds, maximum)).fetchone()
            if not row:
                rejected = max(rejected or 0, start + seconds - current)
    if rejected:
        raise HTTPException(429, 'Too many requests. Please wait before trying again.',
                            headers={'Retry-After': str(rejected)})
