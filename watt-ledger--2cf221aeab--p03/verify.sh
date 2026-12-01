#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
python3 -m unittest -v test_ledger
python3 probe.py > "$d/probe"
cmp evidence/v3-probe.txt "$d/probe"
python3 watt.py replay example.json --trace > "$d/trace"
cmp evidence/example-trace.json "$d/trace"
python3 watt.py study "$d/study"
cmp evidence/study/domain.csv "$d/study/domain.csv"
cmp evidence/study/report.json "$d/study/report.json"
if printf '[[0,0]]' | python3 watt.py replay - > "$d/out" 2> "$d/err"; then exit 1; fi
grep -q 'eligible' "$d/err"
printf 'Verified published example, exact oracle, trace, full study, and invalid-input path.\n'
