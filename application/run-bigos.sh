#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -x "$APP_DIR/.venv/bin/python" ]]; then
  echo "BIGOS nie jest jeszcze zainstalowany. Uruchom ./install.sh"
  exit 1
fi
exec "$APP_DIR/.venv/bin/python" "$APP_DIR/main.py" "$@"
