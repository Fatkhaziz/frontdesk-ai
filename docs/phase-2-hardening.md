# Phase 2: public API and shopping reliability

This change keeps the existing React/FastAPI/Supabase/xAI stack, website layout, owner approval workflow and spending settings. No paid provider calls or live database work are required for development or CI. Large component splitting and the visual redesign are deferred until these fixes have been reviewed.

## Shopping behavior

The assistant still receives recent accepted dialogue, editable preferences, selected vehicles and published source records. It may offer subjective picks, general make/model advice and personalized trade-offs. General advice remains visibly distinct from inventory facts.

Concrete prices, mileage, seats, economy, categorical specifications, availability and feature assertions are checked against the identified vehicle and field, including the cited revision. A value appearing elsewhere in a paragraph's sources cannot establish that value for another named vehicle. Known valid legacy wording remains supported. A new `[[fact:S1]]` source token lets the server insert a complete vehicle/field/value statement; ordinary `[[S1]]` values remain compatible. Unverifiable paragraphs are withheld while independently validated advice can still be delivered with the existing partial-response label.

Natural-language guards are bounded checks, not a general semantic proof. Novel phrasing and model comprehension require separately funded evaluation; this change claims no live quality score. Unknown history, condition, fees and financing must still be confirmed by staff.

Preference removal is scoped to the named requirement. Removing heated seats cannot clear a passenger minimum, budget, drivetrain or another feature. Explicit budget and passenger updates remain supported. Conflicting budget amounts cannot silently select a new hard limit. Fallback applies unambiguous explicit changes and preserves the other saved needs. It provides current published prices/mileage/seats instead of only telling the customer to compare.

Both rejected and failed inference recheck publication before returning facts. An unpublished or changed selection returns a refresh conflict, rather than using an old catalog snapshot in the fallback. Owner-only knowledge suggestions can still operate before a storefront is public, but anonymous storefront reads, chat and inquiries require published content.

## Public API controls

Additive migration `007_public_request_limits.sql` creates independent request buckets. Existing migrations and the spending ledger are unchanged. Apply pending migrations using the existing reviewed deployment procedure before serving the new public POST routes. Do not run the configured live launcher merely to execute tests.

| Operation | Limits per visitor, shared across businesses and workers |
| --- | --- |
| Public shopping assistant and both legacy question routes | 4/minute, 8/hour, 24/day |
| All three public inquiry routes | 5/minute, 20/hour |

These defaults are configurable through five validated server-only environment settings. See [PR #33 activation and live verification](pr-33-activation.md) for allowed ranges, an extended rehearsal configuration and the exact migration/restart procedure. Zero/unlimited values are rejected; quota changes retain historical visitor and spending counters.

These are fixed windows, with atomic database upserts and `429`/`Retry-After` responses. Rejected attempts also count toward the visitor's longer windows. New cookies, request UUIDs and direct `X-Forwarded-For` headers do not reset a quota. Raw IPs and customer content are not stored in the buckets; IP-derived hashes are still pseudonymous identifiers. Expired buckets are lazily deleted on later public submissions.

These quotas supplement the existing shared paid-attempt and conservative spending guards; they do not change authorized dollars, phases, attempt settings or reservations. They are anonymous abuse controls, not authenticated customer identity: shared NAT users share a quota and distributed visitors can still consume shared capacity. Verify production proxy configuration and traffic before choosing different limits. Uvicorn must trust forwarded client addresses only from the actual reverse proxy, never arbitrary internet sources. No client-supplied header is accepted directly by the limiter.

Request bodies are bounded to 1 MiB before JSON parsing, including chunked bodies; existing resized photo uploads remain supported. Responses receive nosniff, frame protection, a referrer policy and baseline CSP restrictions. HSTS is emitted for HTTPS requests. This baseline CSP prevents framing, object embedding and base-URL rewriting; it is not a complete script allowlist. Production TLS/proxy/header behavior remains a deployment verification item.

## Browser recovery and operator capabilities

API requests have a 45-second browser deadline, normalize non-JSON proxy failures, retain request IDs and workspace-onboarding signals, and display server retry delays for throttled requests. They never automatically retry AI actions. Failed inventory loads offer an inline retry. Inquiry inputs are disabled while saving; unchanged retries retain their key and edited submissions receive a fresh key. Staff can draft listings but owner-only publish, unpublish and delete controls are disabled, matching the existing backend authorization.

## Concurrency

Listing publication locks and checks the exact read revision before constructing its snapshot. Repeated publication creates one audit event for an unchanged publication. Knowledge publication similarly locks its saved revision and does not create another event for an unchanged publication. Existing historical events remain intact.

Legacy listing inquiries use a parent-row lock and conflict-safe insertion. A repeated key returns the same inquiry; changed details return conflict. Shopping inquiries obtain published snapshots under the same transaction/locks used to save them, and all inquiry types keep business scope.

## Reproducible verification

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m scripts.evaluate_shopping --output /tmp/frontdesk-shopping-evaluation.json
npm test --prefix frontend
npm run build --prefix frontend
```

The frozen offline set is `tests/evaluations/shopper_conversations.json`: 30 conversations and 60 turns, with vague requests, preference changes, contradictions, outages, off-topic questions, injection attempts and general opinions. Replays assert source enforcement, history transport, retained preferences, fallback outcomes and absence of implicit inquiries using mocked completions. They test application behavior; they do not measure live model extraction or shopper satisfaction.

The GitHub workflow retains existing unit/build/browser and additive-upgrade checks. It additionally runs `scripts.check_postgres_concurrency` against the disposable PostgreSQL service. That script refuses unmarked/non-loopback database targets and exercises simultaneous publication, editing, identical inquiry retries, conflicting payloads, knowledge publication and shared quotas. It uses synthetic records and disables AI. CI results must be checked on the actual PR head before merging.

Local verification: backend suite, offline replay, frontend suite and strict build passed during implementation. Existing mocked vehicle, dealership and three-business browser workflows were exercised. Current exact counts and final CI outcomes belong in the PR/report, since they may change as regression coverage grows. No live Supabase, production database, paid xAI, Safari or full WCAG conformance result is asserted.

## Remaining audit work

The visual direction choice, unified design tokens, full contrast/keyboard/phone polish, page metadata/favicon and route/component splitting remain separate follow-up work. Performance/Lighthouse targets require another measured pass after that work. Backend least-privilege/RLS, MFA, departmental permissions and retention jobs remain the broader roadmap described in the existing requirements.
