#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 probe.py
python3 audit_extra.py
python3 runweir.py replay sample.jsonl "$tmp/run"
diff -r evidence/sample "$tmp/run"
python3 runweir.py study "$tmp/study"
diff -r evidence/study "$tmp/study"
if python3 runweir.py replay sample.jsonl "$tmp/run" 2>"$tmp/err"; then exit 1; fi
grep -q 'already exists' "$tmp/err"
printf '%s\n' '{"arrival":1,"time":1}' '{"arrival":0,"time":0}' > "$tmp/bad"
if python3 runweir.py replay "$tmp/bad" "$tmp/broken" 2>"$tmp/err"; then exit 1; fi
grep -q 'event 2' "$tmp/err"
test ! -e "$tmp/broken"
python3 runweir.py replay /dev/null "$tmp/empty"
python3 - "$tmp/empty/summary.json" <<'PY'
import json, sys
s = json.load(open(sys.argv[1]))
assert s["events"] == s["late"] == s["peak"] == 0 and s["wait_p95"] is None
PY
echo 'Replay, raw paired study, empty input, rollback, and overwrite checks passed.'
