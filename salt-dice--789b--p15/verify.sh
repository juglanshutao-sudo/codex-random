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
if python3 tests/browser.py "$tmp"; then
    :
else
    result=$?
    if [[ "$result" == 77 && "${SALT_REQUIRE_BROWSER:-0}" == 0 ]]; then
        echo 'Core checks passed. Browser checks skipped because Chromium sockets are unavailable; use SALT_REQUIRE_BROWSER=1 for full acceptance.'
        exit 0
    fi
    exit "$result"
fi
cmp "$tmp/voyage.json" evidence/voyage.json
echo 'Browser export reproduced byte for byte.'
