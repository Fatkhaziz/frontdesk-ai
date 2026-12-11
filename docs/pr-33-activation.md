# PR #33: quota settings and existing-installation activation

Status: instructions prepared for review. **Do not execute the installation or live checks until activation is separately authorized.** This document is not evidence that a merge, migration, restart or paid check has happened. The visual redesign remains separate.

## Server-only quotas

All public shopper chat and both public question routes share the chat quota. All three public inquiry routes share the inquiry quota. Limits remain per visitor across dealerships and workers, with persistent database buckets and `429`/`Retry-After`. There is no public override, disable switch or reset endpoint.

| Environment setting | Production default | Allowed range | Extended rehearsal example |
| --- | --- | --- | --- |
| `FRONTDESK_CHAT_PER_MINUTE` | 4 | 1–120 | 30 |
| `FRONTDESK_CHAT_PER_HOUR` | 8 | 1–2000 | 120 |
| `FRONTDESK_CHAT_PER_DAY` | 24 | 1–10000 | 240 |
| `FRONTDESK_INQUIRIES_PER_MINUTE` | 5 | 1–60 | 20 |
| `FRONTDESK_INQUIRIES_PER_HOUR` | 20 | 1–1000 | 100 |

Unset variables retain production defaults. Supplied values must be decimal integer strings; empty, zero, negative, fractional, nonfinite, whitespace-padded and out-of-range values fail validation. Longer-window limits must be at least the shorter-window limits. Validation runs before the server accepts traffic and before the normal launcher applies migrations. Changing settings requires a server restart. Existing visitor counts are preserved; reducing a quota can immediately throttle someone whose earlier count exceeds it.

For extended browser rehearsal, edit only these five entries in the existing private `.env` (replace duplicate entries rather than appending conflicting values):

```dotenv
FRONTDESK_CHAT_PER_MINUTE=30
FRONTDESK_CHAT_PER_HOUR=120
FRONTDESK_CHAT_PER_DAY=240
FRONTDESK_INQUIRIES_PER_MINUTE=20
FRONTDESK_INQUIRIES_PER_HOUR=100
```

These values raise the visitor-request allowance, **not the AI spending allowance**. They do not modify `AI_CALL_LIMIT`, the priced model, dollar ceilings, preparation/presentation phase, historical attempts or reservations. They do not provide 240 funded AI calls. The existing attempt cap or preparation ledger can block requests sooner. For extended testing with no spending at all, use the isolated `python -m scripts.rehearse` server; it simulates Auth and disables paid inference. Its results cannot establish live provider quality.

Do not add `VITE_` equivalents, browser controls, query parameters or special headers. Keep trusted-proxy handling unchanged and verify it separately for hosted deployment. Shared NAT visitors share a quota; this is anonymous abuse control, not verified identity.

## Exact update, migration and restart procedure

This procedure targets the existing configured Mac checkout documented in the README:

```bash
cd '/Users/fatkhazizmukhamedov/Desktop/Gannon/7th semester/Senior Design/frontdesk-ai'
```

The existing `.env`, `.certs`, databases and records stay in place. No seed, inventory cleanup, deletion, counter reset or presentation-mode command is part of this procedure.

1. **Review first.** Wait for the adjustment report and green CI on the exact PR head. Merge PR #33 only after later authorization; no command below merges the PR. These steps use `main` after that approved merge. Do not install from an unreviewed moving branch.

2. **Stop the existing app.** In the Terminal currently running the application on port 8000, press Control+C. Do not terminate unrelated processes. Use a brief maintenance window so old backend code does not serve newly built frontend assets.

3. **Update the checkout.** In the project Terminal:

   ```bash
   git status --short
   git rev-parse HEAD
   ```

   Save the old commit ID privately for rollback. If the status lists local changes, stop and preserve/review those changes; do not reset, delete or overwrite them. With a clean checkout and the approved PR merged:

   ```bash
   git switch main
   git pull --ff-only origin main
   git log -1 --oneline
   ```

   Confirm the resulting main commit contains the reviewed PR. Keep `.env` and certificates; never print or commit their contents.

4. **Set the five quota entries above.** Preserve every existing non-quota setting. Validate the effective quota configuration without accessing the database or AI provider:

   ```bash
   (
     set +vx
     set -a
     source .env
     set +a
     .venv/bin/python -c 'from backend.config import public_quota_settings; print(public_quota_settings())'
   )
   ```

   Only quota numbers are printed. Correct a validation error before proceeding.

5. **Install the pinned dependencies and build the current frontend.** These commands do not load `.env`, migrate a database or request inference:

   ```bash
   .venv/bin/python -m pip install -r requirements.txt
   npm ci --prefix frontend --no-audit --no-fund
   npm run build --prefix frontend
   ```

6. **Apply the additive migration with preservation verification.** This is the first step that writes to the existing database, and is authorized only during the later activation:

   ```bash
   (
     set +vx
     set -a
     source .env
     set +a
     .venv/bin/python -m backend.verify_integration --apply-pending --database-only
   )
   ```

   For the documented installation, migrations 001–006 should already be tracked and unchanged, and `007_public_request_limits.sql` should be applied (or reported already applied on a repeat run). No additional quota migration is needed for environment configurability. The verifier hashes existing application rows before and after, validates migration checksums, checks expected columns and browser-role grants, and reports the preserved attempt count. `schema_migrations` gains the new migration record; existing application rows and accounting must remain unchanged. Stop on any mismatch or unexpected schema state. Never edit an already-applied migration to make verification pass.

7. **Restart using the existing approved preparation launcher:**

   ```bash
   bash scripts/launch-showcase.sh --practice
   ```

   Use **no extra flags**: no `--with-second-dealership`, `--with-examples`, `--presentation` or `--verify-live`. The normal launcher rechecks the migrations idempotently, rebuilds, and starts port 8000. It makes no inference request. Its existing preparation configuration remains unchanged: attempt cap 200, declared starting allowance $4.97, preparation ceiling $1.00, presentation reserve $3.50. These are the existing README/launcher settings, not newly granted credit; persisted spending/attempts are not reset. If the actual installation uses a stricter custom launch configuration instead, retain that launch configuration rather than replacing it with these defaults.

8. **Check the restarted website without paid inference.** Open `http://127.0.0.1:8000/` and `/operator`. Confirm the directory and the two existing dealerships load with their existing published inventory. Sign in as the existing owner; check listing/FAQ/inquiry records. Opening pages and Request log does not request AI. Record the installed commit and the effective quota values. Check the preserved attempt count and preparation ledger against their prior values before sending a paid request.

To return to production quotas after rehearsal, replace only the five quota entries with the production values in the table and restart the same way. This retains request buckets and all historical spending.

If startup fails, keep the server stopped and report the error; do not clear tables or loosen spending limits. A rollback to the saved old code commit leaves additive migration 007 and its history intact—do not run a down migration. Restore the prior runtime configuration, rebuild the old frontend, and restart only after reviewing the rollback. Do not use a destructive Git reset on local work.

## Live verification after activation

These checks are pending. They are performed in the actual website using the existing owner account and published records, not by running the mocked CI scripts or the direct-API `--verify-live` acceptance routine. The direct-API routine does not prove a reply was displayed in the browser.

Before the first paid action:

- Confirm Request log shows a configured ledger in **preparation** mode, unused preparation allowance and remaining attempts. If the ledger is absent, exhausted, in presentation mode or the model differs from the existing priced configuration, stop. Do not initialize a new allowance, raise ceilings, change phase, clear counters or change the model to get a pass.
- Confirm actual provider credit privately; the app's owner-declared starting allowance is not a live provider balance. Do not top up or enable overages. Pause other paid testing so observed accounting changes can be attributed to this sequence.
- Use synthetic shopper text and no customer contact/credentials. Record published vehicle IDs/revisions and owner business scope. Keep screenshots and evidence private; never capture bearer tokens or passwords.
- Make at most **five deliberate initial AI requests** in this sequence: first chat, preference follow-up, second-dealership chat, owner FAQ suggestions, and one listing description. Each still goes through the existing atomic reservation and attempt guards. There is no promise the remaining allowance can fund all five. Stop paid checks on the first unexpected failure or insufficient allowance; no automatic retries or switching to presentation allowance.

| Check | Website action | What establishes success |
| --- | --- | --- |
| Customer chat | In dealership A select two existing published vehicles. Send “My vehicle-price budget is $25,000. I need five seats for commuting. What would you pick and why?” | One explicit assist request; matching request/task evidence; an accepted, source-checked live reply actually visible in the conversation. Check quoted values against A's published revisions. Record no matches honestly if that is the inventory result. |
| Preference-changing follow-up | In that same conversation send “Raise my vehicle-price budget to $30,000; retain my other needs.” | Prior context remains in the request; the visible preferences show $30,000 and the retained requirements. The actual accepted response is displayed. A network response alone is not enough. |
| Switch dealerships | Use All dealerships, open existing dealership B, and inspect selection/preferences/thread before sending a fresh shopping question. | A fresh thread/selection/preferences, B-only inventory and sources, and no A data in the request or reply. One B chat request may then establish live delivery there. Navigation alone must not trigger inference. |
| Owner FAQ suggestions | In the existing owner's Owner knowledge view, click Suggest customer questions with AI once, with no unsaved owner edits. | Correct-business task with provider success and accepted application outcome; suggested question cards actually appear as unsaved/private UI content. Do not save, approve, publish or discard the owner's work. If duplicates produce no new cards, record “no new suggestion demonstrated,” not a new-card success. |
| Listing description | Create one clearly identified **new private verification draft** using copied approved facts, record its new ID, and use Generate with Grok once. Do not edit an existing listing. | Correct listing/task evidence, successful validated draft response, saved private revision and actual generated description visible in the editor. Never publish the verification draft. Leave its ID recorded for owner review rather than deleting history automatically. |

After each paid action, inspect Request log and the browser Network response, and record the evidence below. Refreshing the log does not make an inference request. For listing drafts, legacy `ai_tasks.status` records the provider outcome; it has no separate `assistant_runs.application_outcome`. Confirm endpoint success, the saved private revision and visible editor text separately. Do not label its provider outcome as proof of display.

| Action | Request/task ID | Provider outcome | Application outcome | Visible website result | Preference/source check | Attempts and conservative reservation delta |
| --- | --- | --- | --- | --- | --- | --- |
| A chat | pending | pending | pending | pending | pending | pending |
| Preference follow-up | pending | pending | pending | pending | pending | pending |
| B navigation/chat | pending | pending | pending | pending | pending | pending |
| Owner FAQ suggestions | pending | pending | pending | pending | pending | pending |
| Private listing draft | pending | pending | endpoint/revision check pending | pending | pending | pending |

Report each layer independently:

- **Provider succeeded**: a completion was received and recorded. This can still be rejected by the application.
- **Application accepted**: source/shape/preference checks passed. A partial answer is `accepted_with_limits`, not a fully verified response.
- **Website displayed**: the expected answer/cards/description actually appeared in the active page, with no browser error and with correct scope/context.
- **Fallback displayed**: the website remained useful, but live AI delivery did not pass. HTTP 200, a Thinking indicator, a provider ID or an increased attempt counter is not enough to claim live website success.

At completion, report every pass/failure/unverified item, the actual provider and application outcomes, partial/fallback behavior, visible UI evidence, and preparation allowance/attempts remaining. Historical counters and reservations must increase only for actual attempted work; never reset or refund them to improve the report. Existing public snapshots and owner records remain unchanged; only normal AI task evidence and the explicitly identified new private verification draft are added.
