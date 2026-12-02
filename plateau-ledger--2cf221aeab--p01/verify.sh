#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python3 -m unittest -v test_calibration
python3 ledger.py fit example.csv --at -1 1.5 4 > "$tmp/fit.json"
cmp "$tmp/fit.json" evidence/example.json
python3 ledger.py study "$tmp/results"
python3 check_study.py evidence/study "$tmp/results"
python3 ledger.py fit example.csv --audit > "$tmp/audit.json"
cmp "$tmp/audit.json" evidence/audit.json
if python3 ledger.py study "$tmp/results"; then exit 1; fi
printf 'x,y\n1,inf\n' > "$tmp/invalid.csv"
if python3 ledger.py fit "$tmp/invalid.csv"; then exit 1; fi
python3 - "$tmp" <<'PY'
from pathlib import Path
import csv, json, sys
p=Path(sys.argv[1])
r=json.loads((p/"fit.json").read_text())
assert r["models"]["pava"] == [1,2.75,2.75,4.4]
assert [v["clipped"] for v in r["queries"]] == [True, False, True]
rows=list(csv.DictReader((p/"results/trials.csv").open()))
assert len({(r["curve"],r["sigma"],r["seed"],r["method"]) for r in rows}) == len(rows) == 576
print("Weighted pool, clipping flags, all 576 trial rows and retained study verified.")
PY
python3 -m unittest -v test_influence
python3 ledger.py influence leverage.csv --station 2 > "$tmp/leverage.json"
cmp "$tmp/leverage.json" evidence/leverage.json
python3 ledger.py panel "$tmp/panel"
for file in cases.csv rankings.csv summary.json; do
    cmp "$tmp/panel/$file" "evidence/influence/$file"
done
if python3 ledger.py panel "$tmp/panel"; then exit 1; fi
if python3 ledger.py influence leverage.csv --station 9; then exit 1; fi
