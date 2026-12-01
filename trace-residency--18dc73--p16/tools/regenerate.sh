#!/bin/sh
# Regenerate in a new temporary directory to preserve the checked-in raw capture.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
out=$(mktemp -d)
cd "$out"
iverilog -g2012 -s top -o run.vvp "$root/samples/turnaround.v"
vvp run.vvp
python3 "$root/residency.py" turnaround.vcd --signal top.link > result.csv
diff -u "$root/evidence/turnaround-summary.csv" result.csv
echo "Verified wave and report in $out"
