#!/usr/bin/env bash
#
# run.sh - one-shot local launcher for EDR GROUPS
# Sets up the Django backend and Next.js frontend if needed, then runs both.
#
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
VENV_DIR="$BACKEND_DIR/.venv"

BACKEND_HOST="${BACKEND_HOST:-127.0.0.1}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"

# ---------- helpers ----------
log()  { printf '\033[1;34m[run]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[run]\033[0m %s\n' "$*" >&2; }
err()  { printf '\033[1;31m[run]\033[0m %s\n' "$*" >&2; }

need() {
  if ! command -v "$1" >/dev/null 2>&1; then
    err "Required command '$1' not found in PATH."
    exit 1
  fi
}

port_busy() {
  python3 - "$1" <<'PY'
import socket, sys
port = int(sys.argv[1])
busy = False
for family, address in ((socket.AF_INET, ("0.0.0.0", port)), (socket.AF_INET6, ("::", port))):
    sock = socket.socket(family)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(address)
    except OSError:
        busy = True
    finally:
        sock.close()
raise SystemExit(0 if busy else 1)
PY
}

next_free_port() {
  local port="$1"
  while port_busy "$port"; do
    port=$((port + 1))
  done
  printf '%s' "$port"
}

claim_port() {
  local name="$1" port="$2" fallback="$3"
  if port_busy "$port"; then
    warn "Port $port ($name) is already in use; trying $fallback instead."
    port="$fallback"
  fi
  if port_busy "$port"; then
    port="$(next_free_port $((port + 1)))"
    warn "Port $fallback is busy too; using $port for $name."
  fi
  printf '%s' "$port"
}

PIDS=()
kill_tree() {
  local pid="$1" child
  for child in $(pgrep -P "$pid" 2>/dev/null || true); do
    kill_tree "$child"
  done
  if kill -0 "$pid" >/dev/null 2>&1; then
    kill "$pid" >/dev/null 2>&1 || true
  fi
}
cleanup() {
  trap - INT TERM EXIT
  log "Stopping services..."
  for pid in "${PIDS[@]:-}"; do
    kill_tree "$pid"
  done
  wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

# ---------- prerequisites ----------
need python3
need npm

# ---------- backend setup ----------
setup_backend() {
  if [ ! -d "$VENV_DIR" ]; then
    log "Creating Python virtualenv at backend/.venv"
    python3 -m venv "$VENV_DIR"
  fi

  # shellcheck disable=SC1091
  source "$VENV_DIR/bin/activate"

  if ! python -c "import django" >/dev/null 2>&1; then
    log "Installing backend dependencies"
    python -m pip install --upgrade pip >/dev/null
    python -m pip install -r "$BACKEND_DIR/requirements.txt"
  fi

  if [ ! -f "$BACKEND_DIR/.env" ]; then
    log "Creating backend/.env from .env.example"
    cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
  fi

  log "Applying database migrations"
  ( cd "$BACKEND_DIR" && python manage.py migrate --noinput )
}

# ---------- frontend setup ----------
setup_frontend() {
  if [ ! -f "$FRONTEND_DIR/.env.local" ]; then
    log "Creating frontend/.env.local from .env.example"
    cp "$FRONTEND_DIR/.env.example" "$FRONTEND_DIR/.env.local"
  fi

  if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
    log "Installing frontend dependencies"
    ( cd "$FRONTEND_DIR" && npm install )
  fi
}

run_backend() {
  log "Starting Django backend on http://$BACKEND_HOST:$BACKEND_PORT"
  ( cd "$BACKEND_DIR" && exec python manage.py runserver "$BACKEND_HOST:$BACKEND_PORT" ) &
  PIDS+=("$!")
}

run_frontend() {
  log "Starting Next.js frontend on http://localhost:$FRONTEND_PORT"
  local api_url="${NEXT_PUBLIC_API_URL:-http://127.0.0.1:$BACKEND_PORT/api/v1}"
  ( cd "$FRONTEND_DIR" && NEXT_PUBLIC_API_URL="$api_url" exec npm run dev -- --port "$FRONTEND_PORT" ) &
  PIDS+=("$!")
}

# ---------- main ----------
log "EDR GROUPS local launcher"
setup_backend
setup_frontend

BACKEND_PORT="$(claim_port backend "$BACKEND_PORT" $((BACKEND_PORT + 1)))"
FRONTEND_PORT="$(claim_port frontend "$FRONTEND_PORT" $((FRONTEND_PORT + 1)))"
export FRONTEND_ORIGIN="${FRONTEND_ORIGIN:-http://localhost:$FRONTEND_PORT}"

run_backend
run_frontend

log "Backend:  http://$BACKEND_HOST:$BACKEND_PORT  (health: /api/v1/health/, admin: /admin/, docs: /api/docs/)"
log "Frontend: http://localhost:$FRONTEND_PORT"
log "Press Ctrl+C to stop."

# Wait for either process to exit, then clean up the rest.
wait -n "${PIDS[@]}"
