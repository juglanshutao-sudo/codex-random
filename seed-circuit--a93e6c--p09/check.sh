#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
python tests/v0.py | diff - evidence/v0.json
node tests/check.js | diff - evidence/engine-v1.json
python tests/browser.py
