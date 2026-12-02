#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 evidence/v0/probe.py > "$work/probe.csv"
diff evidence/v0/raw.csv "$work/probe.csv"
python3 arc.py --out "$work/refit"
python3 check.py "$work/refit"
python3 check.py evidence/v1/default
python3 arc.py --anchors=0,25,50 --ppm 0 --out "$work/zero"
python3 - "$work/zero/points.csv" <<'PY'
import csv, sys
with open(sys.argv[1]) as f:
    for r in csv.DictReader(f):
        assert all(r[k] == r["nominal_error_c"] for k in ("cal_lo_c","read_hi_c","joint_lo_c","joint_hi_c"))
PY
if python3 arc.py --out "$work/refit" 2>/dev/null; then exit 1; fi
if python3 arc.py --anchors=0,0,20 --out "$work/bad" 2>/dev/null; then exit 1; fi
if python3 arc.py --ppm nan --out "$work/bad" 2>/dev/null; then exit 1; fi
test ! -e "$work/bad"
echo "Zero-noise, duplicate-anchor, nonfinite-amplitude and overwrite checks passed."
PYTHONDONTWRITEBYTECODE=1 python3 resolution.py > "$work/printing.csv"
cmp "$work/printing.csv" evidence/v3/printing.csv
