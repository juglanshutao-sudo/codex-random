#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
python tests/v0.py | diff - evidence/v0.json
node tests/check.js | diff - evidence/engine-v3.json
node tests/public.js | diff - evidence/fairness-v2.json
node tests/outcomes.js | diff - evidence/outcomes-v3.json
python tests/mobile_view.py --expect-visible
python tests/browser.py
