#!/bin/sh
# Run the field and numerical checks, including a standalone archive reopen.
set -eu
cd "$(dirname "$0")"
scratch_dir=$(mktemp -d)
trap 'rm -rf "$scratch_dir"' EXIT
export PYTHONDONTWRITEBYTECODE=1
python3 --version
python3 experiments/v0.py
python3 -m unittest discover -s tests -v
python3 dogleg.py save examples/volve-f1.csv --frame examples/volve-frame.json -o "$scratch_dir/f1.json"
python3 dogleg.py query examples/volve-f1.csv 3505 3580.5 3632 --frame examples/volve-frame.json -o "$scratch_dir/from-csv.csv"
python3 dogleg.py query "$scratch_dir/f1.json" 3505 3580.5 3632 -o "$scratch_dir/reopened.csv"
cmp "$scratch_dir/from-csv.csv" "$scratch_dir/reopened.csv"
cmp evidence/queries.csv "$scratch_dir/reopened.csv"
echo 'PASS: offline archive matches CSV input and the published demo transcript byte for byte'
python3 dogleg.py verify-source "$scratch_dir/f1.json" examples/volve-f1.csv
python3 examples/controls/prepare.py > "$scratch_dir/controls.csv"
python3 examples/controls/prepare.py --inject > "$scratch_dir/shift.csv"
cmp "$scratch_dir/controls.csv" examples/controls/volve-grid.csv
cmp "$scratch_dir/shift.csv" examples/controls/volve-east-shift.csv
python3 dogleg.py audit "$scratch_dir/f1.json" --controls "$scratch_dir/controls.csv" --control-frame examples/controls/volve-grid-frame.json --limit .00001 -o "$scratch_dir/control-report.csv"
cmp "$scratch_dir/control-report.csv" evidence/v3/control-report.csv
rc=0
python3 dogleg.py audit "$scratch_dir/f1.json" --controls "$scratch_dir/shift.csv" --control-frame examples/controls/volve-grid-frame.json --limit .01 -o "$scratch_dir/shift-report.csv" || rc=$?
test "$rc" -eq 3
cmp "$scratch_dir/shift-report.csv" evidence/v3/east-shift-report.csv
echo 'PASS: control coordinates reproduced from publication, both reports reopened and checked'
