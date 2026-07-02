#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -f venv/bin/activate ]]; then
  # shellcheck disable=SC1091
  source venv/bin/activate
fi

pip install -e ".[dev]" -q

echo "==> 启动 AlphaAgent Web (http://127.0.0.1:8000)"
alphagent-server --reload &
SERVER_PID=$!

cleanup() {
  kill "$SERVER_PID" 2>/dev/null || true
}
trap cleanup EXIT

sleep 2
echo "==> 在浏览器打开 http://127.0.0.1:8000"
