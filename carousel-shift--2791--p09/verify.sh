#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python tools/spike.py
node tests/engine.test.mjs
node tests/records.test.mjs
python tools/oracle.py | node tests/crosscheck.mjs
python tests/browser.py "$@"
