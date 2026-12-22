#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p /tmp/opencode/edr-staging
if [[ -z "${STAGING_DATABASE_URL:-}" && -f /tmp/opencode/edr-staging/pg.env ]]; then
  source /tmp/opencode/edr-staging/pg.env
fi
: "${STAGING_DATABASE_URL:?STAGING_DATABASE_URL must be set}"

export DATABASE_URL="$STAGING_DATABASE_URL"
export MEDIA_ROOT="${E2E_MEDIA_ROOT:-/tmp/opencode/edr-staging/media}"
export DJANGO_ENV=test
export DJANGO_DEBUG=False
export DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
export FRONTEND_ORIGIN=http://127.0.0.1:3010
export NEXT_PUBLIC_API_URL=http://127.0.0.1:8010/api/v1
export NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8010/api/v1
export E2E_FRONTEND_URL=http://127.0.0.1:3010
export E2E_DJANGO_PYTHON="$ROOT/backend/.venv/bin/python"

BACKEND_PID=""
FRONTEND_PID=""
cleanup() {
  [[ -n "$FRONTEND_PID" ]] && kill "$FRONTEND_PID" 2>/dev/null || true
  [[ -n "$BACKEND_PID" ]] && kill "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT

if ! curl -fsS http://127.0.0.1:8010/api/v1/health/ >/dev/null 2>&1; then
  (cd "$ROOT/backend" && nohup .venv/bin/python manage.py runserver 127.0.0.1:8010 --noreload >/tmp/opencode/edr-staging/backend-8010.log 2>&1) &
  BACKEND_PID=$!
  for _ in $(seq 1 60); do
    curl -fsS http://127.0.0.1:8010/api/v1/health/ >/dev/null 2>&1 && break
    sleep 1
  done
fi

if ! curl -fsS http://127.0.0.1:3010/login >/dev/null 2>&1; then
  (cd "$ROOT/frontend" && nohup npm run dev -- -p 3010 >/tmp/opencode/edr-staging/frontend-3010.log 2>&1) &
  FRONTEND_PID=$!
  for _ in $(seq 1 90); do
    curl -fsS http://127.0.0.1:3010/login >/dev/null 2>&1 && break
    sleep 1
  done
fi

"$E2E_DJANGO_PYTHON" "$ROOT/tests/browser/test_portal_e2e.py"
