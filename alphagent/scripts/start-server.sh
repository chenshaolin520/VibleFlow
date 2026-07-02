#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -f venv/bin/activate ]]; then
  # shellcheck disable=SC1091
  source venv/bin/activate
fi

exec alphagent-server --host "${ALPHAGENT_HOST:-127.0.0.1}" --port "${ALPHAGENT_PORT:-8000}" "$@"
