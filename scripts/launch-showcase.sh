#!/usr/bin/env bash
# Run in the configured checkout. No credentials are printed or copied.
set +vx
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -f .env || ! -x .venv/bin/python ]]; then
  echo 'Use the existing configured FrontDesk AI checkout with .env and .venv.' >&2
  exit 1
fi
set -a
source .env
set +a
export QUESTION_MODE=ai DRAFT_AI_ENABLED=1 AI_CALL_LIMIT=200
export FRONTDESK_OPERATOR_SIGNUP="${FRONTDESK_OPERATOR_SIGNUP:-1}"
export AI_AUTHORIZED_REMAINING_USD=4.97 AI_PREPARATION_BUDGET_USD=1.00 AI_PRESENTATION_RESERVE_USD=3.50
.venv/bin/python -c 'from backend.config import public_quota_settings; public_quota_settings()'
.venv/bin/python -m backend.verify_integration --apply-pending
.venv/bin/python -m backend.practice "${1:---practice}"
npm run build --prefix frontend
if [[ " ${*:2} " == *" --with-second-dealership "* ]]; then
  .venv/bin/python -m scripts.seed_second_dealership --confirm-synthetic
  .venv/bin/python -m scripts.seed_showcase --confirm-synthetic --refresh-existing
  .venv/bin/python -m scripts.tidy_inventory --confirm-synthetic
fi
if [[ " ${*:2} " == *" --verify-live "* ]]; then
  if ! .venv/bin/python -m scripts.acceptance_live; then
    echo 'Live AI check did not pass. No automatic retry. Starting the updated website; keep the saved evidence for diagnosis.' >&2
  fi
fi
exec .venv/bin/python -m backend.local
