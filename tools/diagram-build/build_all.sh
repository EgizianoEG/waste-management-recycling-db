#!/usr/bin/env bash
set -euo pipefail
PY="$(command -v python3 || command -v python)"
exec "$PY" "$(dirname "$0")/build.py" svg-pdf
