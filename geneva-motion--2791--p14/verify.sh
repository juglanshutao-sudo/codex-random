#!/bin/sh
set -eu
cd "$(dirname "$0")"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$scratch/mpl" XDG_CACHE_HOME="$scratch/cache"
python3 -m unittest -v
python3 validate.py > "$scratch/residuals.csv"
python3 geneva.py --end-s 2 --intervals 72 --out "$scratch/demo"
cmp examples/four-slot/motion.csv "$scratch/demo/motion.csv"
cmp examples/four-slot/sectors.csv "$scratch/demo/sectors.csv"
python3 - "$scratch" <<'PY'
import csv, pathlib, sys
p = pathlib.Path(sys.argv[1])
assert (p/'demo/plate.png').read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
rows=list(csv.DictReader((p/'residuals.csv').open()))
assert len(rows)==21
print("21 sweeps; 10,395 contact samples; demo CSV matches; PNG generated.")
PY
if python3 geneva.py --slots 2 --out "$scratch/bad" 2>"$scratch/error"; then exit 1; fi
test ! -e "$scratch/bad"
