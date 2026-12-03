#!/bin/sh
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd)
out=${1:-reproduced}
mkdir -p "$out"
out=$(CDPATH= cd "$out" && pwd)
cd "$here"
python3 -B v0_probe.py > "$out/v0.txt"
python3 -B test_bragg.py > "$out/tests.txt" 2>&1 || { cat "$out/tests.txt"; exit 1; }
python3 -B bragg.py inspect examples/diamond.json 2 0 0 > "$out/diamond200.txt"
python3 -B bragg.py inspect examples/diamond.json 1 1 1 > "$out/diamond111.txt"
python3 -B bragg.py inspect examples/body.json 1 0 0 > "$out/body100.txt"
python3 -B bragg.py inspect examples/binary.json -1 0 0 --weight 2=1001/1000 > "$out/weak.txt"
python3 -B bragg.py scan examples/diamond.json --limit 1 > "$out/example-scan.csv"
python3 -B experiment.py --out "$out"
python3 -B bragg.py inspect examples/diamond.json 2 2 2 > "$out/diamond222.txt"
python3 -B bragg.py inspect examples/body.json 1 0 0 --threshold 1e-40 > "$out/body100-ultra.txt"
python3 -B boundary_study.py --out "$out"
python3 -B test_boundaries.py > "$out/boundary-tests.txt" 2>&1 || { cat "$out/boundary-tests.txt"; exit 1; }
