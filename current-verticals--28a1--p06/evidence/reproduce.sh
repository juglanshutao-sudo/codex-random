#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT
python3 experiments/v0.py
python3 examples/convert_sheet.py > "$tmpdir/red_creek_si.csv"
cmp examples/red_creek_si.csv "$tmpdir/red_creek_si.csv"
for pair in 'paired paired' 'reverse reverse' 'red_creek_si red-creek'; do
  set -- $pair
  python3 gauging.py --profile natural "examples/$1.csv" "$tmpdir/$2"
  diff -ru "demo/$2" "$tmpdir/$2"
done
python3 -B -m unittest -v
