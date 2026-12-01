#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 checks.py
python3 multiscale.py > "$tmp/multiscale.json"
python3 atlas.py budget examples/two-node.json --tolerance .05 > "$tmp/budget.json"
python3 atlas.py trace examples/two-node.json --step 1.25 --duration 1.25 > "$tmp/trace.csv"
python3 - "$tmp/trace.csv" <<'PY'
import csv, sys
with open(sys.argv[1]) as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 4
assert float(rows[1]["overshoot_K"]) == .25
assert abs(float(rows[3]["T1_K"]) - 5/41) < 1e-14
PY
python3 atlas.py scan examples/islands.json > "$tmp/scan.csv"
test "$(wc -l < "$tmp/scan.csv")" -eq 17
printf '%s\n' '{"capacity":[1],"temperature":[-2],"edges":[]}' > "$tmp/bad.json"
if python3 atlas.py limits "$tmp/bad.json" > "$tmp/out" 2> "$tmp/err"; then exit 1; fi
grep -q 'Kelvin' "$tmp/err"
if python3 atlas.py trace examples/star.json --step 0 > "$tmp/out" 2> "$tmp/err"; then exit 1; fi
grep -q 'positive' "$tmp/err"
