#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cleanup() {
  echo ""
  echo "Deteniendo YouTube Curator..."
  kill 0 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "▶ Iniciando backend (http://localhost:8010)..."
(cd "$ROOT_DIR/backend" && uv run uvicorn app.main:app --reload --port 8010) &

echo "▶ Iniciando frontend (http://localhost:5175)..."
(cd "$ROOT_DIR/frontend" && npm run dev) &

wait
