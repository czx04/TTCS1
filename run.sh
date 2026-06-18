#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

BACKEND_PID=""
FRONTEND_PID=""

export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}"
export TRANSFORMERS_OFFLINE="${TRANSFORMERS_OFFLINE:-1}"
export EMBED_OFFLINE="${EMBED_OFFLINE:-1}"
export OLLAMA_OFFLINE="${OLLAMA_OFFLINE:-1}"

cleanup() {
  echo
  echo "Stopping servers..."
  if [[ -n "$FRONTEND_PID" ]] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    kill "$FRONTEND_PID"
  fi
  if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill "$BACKEND_PID"
  fi
}

trap cleanup EXIT INT TERM

if [[ ! -f "$FRONTEND_DIR/package.json" ]]; then
  echo "Missing frontend/package.json"
  exit 1
fi

if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
  echo "Installing frontend dependencies..."
  (cd "$FRONTEND_DIR" && npm install)
fi

echo "Starting backend: http://127.0.0.1:8000"
(cd "$BACKEND_DIR" && python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACKEND_PID=$!

echo "Starting frontend: http://127.0.0.1:5173"
(cd "$FRONTEND_DIR" && npm run dev) &
FRONTEND_PID=$!

echo
echo "Servers are running:"
echo "  Backend : http://127.0.0.1:8000"
echo "  Frontend: http://127.0.0.1:5173"
echo
echo "Press Ctrl+C to stop."

wait "$BACKEND_PID" "$FRONTEND_PID"
