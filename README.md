# FrontDesk AI

A small-business receptionist project. Fall Release 1 demonstrates a dealership: owner-assisted knowledge preparation, reviewed publication, published vehicle comparison, personalized AI shopping and explicit staff handoff. The final scope includes dealership, salon and photography workflows.

## Project documents

[Open the current team document index](docs/README.md) for the report, specifications, slides, technical guide, earlier team records and Blackboard deliverable checklist.

## Current release

The customer home lists published dealerships. Each storefront has its own Inventory, Compare, AI chat and FAQs. Operators sign in at `/operator`. Open-ended AI chat sends the buyer's current question and preferences to Grok. Straightforward fuel-economy comparisons use published ratings directly. The backend checks inventory claims against published evidence and labels general Grok shopping opinions as **AI buying advice**. The comparison tools can also answer from published specs when live AI is unavailable. Owners manage knowledge and inquiries from the dashboard. Request evidence is available in the owner's **Request log**. The [live walkthrough](docs/showcase-release.md) maps each action to its code and tables.

- [Complete requirements, use cases and measurable targets](docs/requirements.md)
- [Current technical design and code/data map](docs/detailed-design.md)
- [Live walkthrough and technical reference](docs/showcase-release.md)
- [Read-only password and AI evidence queries](docs/evidence-queries.sql)
- [20-minute presentation with speaking notes](docs/presentation-notes.md)
- [Presentation slide file copy](docs/FrontDesk_AI_End_of_Semester_Presentation.pdf)
- [Practice guide in Word](docs/FrontDesk_AI_Practice_Showcase_and_Technical_Guide.docx)
- [Team project report](docs/FrontDesk_AI_Team_Project_Report.docx)
- [Current requirements in Word](docs/FrontDesk_AI_Requirements_Use_Cases_and_Constraints.docx)
- [Current detailed design in Word](docs/FrontDesk_AI_Detailed_System_Design_v7.docx)

## Start in the existing configured Mac checkout

Pull the merged main branch. Stop the earlier server in its Terminal with Control+C. Keep the existing private `.env` and certificates; never commit them. Then run:

```bash
bash scripts/launch-showcase.sh --practice --with-second-dealership
```

Open http://127.0.0.1:8000/ for the customer directory and http://127.0.0.1:8000/operator for operator sign-in. The flag adds Ridgeway Auto with a Chevrolet Bolt EV and a Kia Telluride and a sample FAQ in a separate business record. The original dealership needs at least two published listings for comparison.

The launcher applies additive migration 006, checks existing-row preservation, builds and starts the app. It makes **no inference request**. Historical usage is preserved. The shared conservative ledger limits preparation to $1.00 from the owner-declared $4.97 remaining allowance and protects at least $3.50 while preparation mode is active. An attempt count is not the provider dollar balance. Verify actual credit separately. No purchases, top-ups, counter resets or automatic paid retries occur.

Rehearse by sending your first question and a follow-up in **AI chat**. Automated checks simulate Auth and Grok. Your live rehearsal verifies the actual account configuration and provider replies.

### Operator accounts

Open **Operator sign-in → Register a new business** and enter the business name, email and password. After confirming the email and signing in, the operator lands in Business settings. The backend verifies the account with Supabase Auth and creates the business and its owner membership in one transaction. Returning operators keep their existing workspace. An account registered before the form collected the business name can enter it once from the app.

For hosted signup, enable `FRONTDESK_OPERATOR_SIGNUP=1`, enable Supabase email signup, add the hosted operator URL to the redirect allowlist, and configure custom SMTP for confirmation emails to external addresses.

**Show new business registration without waiting for an email.** With the frontend already built, run `.venv/bin/python -m scripts.rehearse` in a second Terminal tab. At [Operator sign-in on port 8002](http://127.0.0.1:8002/operator), click **Register a new business**. Enter a name, an unused `@example.invalid` email and a synthetic password such as `Rehearsal9!`. The rehearsal simulates email confirmation and opens Business settings through the same workspace creation code. New workspaces are private until the owner publishes. The rehearsal uses a temporary database that resets at shutdown.

**Ridgeway showcase account recovery.** Ridgeway Auto is an existing workspace seeded by the showcase launcher. If its original login needs to be set up on a fresh showcase database, confirm the dedicated account in Supabase Authentication, launch once with `--with-second-dealership`, then link the confirmed account from the project folder:

```bash
(set -a; source .env; set +a; .venv/bin/python -m scripts.link_ridgeway_operator --email 'ridgeway.operator@example.com')
```

Use the same email you entered in Supabase. The command leaves any existing membership intact. Then sign in at `/operator` with that email and the password you set. For the offline rehearsal at port 8002, use `owner-ridgeway@example.invalid` and the rehearsal password `rehearsal`.

Before the presentation, the owner can deliberately launch:

```bash
bash scripts/launch-showcase.sh --presentation
```

This changes the existing ledger phase, without granting new credit or clearing reservations.

## PR #33 installation update

The [activation and live verification guide](docs/pr-33-activation.md) contains server quota settings, a rehearsal profile, existing-installation migration/restart commands and separate provider/application/browser acceptance criteria. These are prepared steps, not a performed deployment.

## Verification

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m scripts.evaluate_shopping --output /tmp/frontdesk-shopping-evaluation.json
npm test --prefix frontend
npm run build --prefix frontend
```

The [Phase 2 hardening notes](docs/phase-2-hardening.md) describe source-bound inventory assertions, failure recovery, visitor throttling and concurrency checks. The frozen offline evaluation replays 30 shopper conversations with mocked completions; it does not score live model quality.

The [verification workflow](https://github.com/Fatkhaziz/frontdesk-ai/actions) checks Python 3.9/3.12, a disposable PostgreSQL upgrade preserving legacy records, and rendered desktop/mobile workflows with simulated Auth/Grok. CI does not establish real sign-in, live inference quality or production readiness.

The actual model call is `provider_call` in `backend/showcase_ai.py`. Newer evidence is `ai_tasks` joined to `assistant_runs`; older business-profile Q&A uses `ai_interaction_evidence`. Inquiries are separate customer work. Password hashes are managed by Supabase Auth in `auth.users.encrypted_password`; `memberships` contains business authorization, not passwords.

## Final-system scope

Four roles and departments, resource bookings, phone reception, reminders, subscription sandbox, full dealership operations and complete salon/studio workflows remain the spring plan. Current table access is restricted through backend checks and revoked browser-role grants; RLS policies, enforced MFA and retention jobs are not claimed implemented. Public question/chat and inquiry requests now have shared visitor quotas; see [Phase 2 hardening](docs/phase-2-hardening.md) for limits, migration requirements and verification boundaries. SQLite is an isolated test adapter, not the deployment database. The current Mac application host will be replaced by a hosted HTTPS service; Grok and Supabase are already external services.

### Add a vehicle from the catalog

In **Operator → Listings → New listing**, choose catalog year, make, model, and trim or EPA configuration. FuelEconomy.gov fills drivetrain, fuel type, transmission and available fuel economy estimates. Enter the actual listing price, mileage and any documented features. The editor finds a licensed catalog photo by make and model, with photo details available from the image’s information icon. Choose **Upload photo** to use an image from your device. Save the listing to keep the uploaded photo, then approve and publish the saved revision to show it to customers. The bundled photos were resized and converted to WebP under their original licenses. Owners can publish reviewed facts with an optional description.

New operator accounts require at least eight characters with uppercase, lowercase, a number and a symbol. Set the same minimum length and required character groups in the live Supabase project’s Auth password policy so the provider enforces the rules as well.

Uploaded photos are resized to JPEG and stored in the listing’s `facts.uploaded_photo` field. They follow the same private-draft and published-snapshot rules as the other listing facts and are excluded from AI prompts. The showcase launcher also fills known legacy sample specifications and unpublishes exact duplicate sample records through `scripts/tidy_inventory.py`.
