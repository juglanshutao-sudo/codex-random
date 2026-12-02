#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
node tests/probe.cjs > "$tmp/v0.json"
cmp evidence/v0.json "$tmp/v0.json"
node tests/rules.cjs > "$tmp/rules.log"
cmp evidence/rules.log "$tmp/rules.log"
echo 'V0 exact outcomes and 4,608 simulated expeditions reproduced.'
python3 tests/browser.py "$tmp"
cmp "$tmp/voyage.json" evidence/voyage.json
echo 'Browser export reproduced byte for byte.'
