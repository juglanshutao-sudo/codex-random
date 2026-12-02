#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 evidence/probe.py > "$work/probe.txt"
cmp evidence/probe.txt "$work/probe.txt"
python3 examples/make_variable.py "$work/variable.sgy"
python3 tracebook.py build "$work/variable.sgy" "$work/variable.sqlite"
python3 tracebook.py list "$work/variable.sqlite" > "$work/variable.csv"
cmp evidence/variable.csv "$work/variable.csv"
python3 tracebook.py build examples/sos4-prefix.sgy "$work/field.sqlite" --allow-rev0
python3 tracebook.py list "$work/field.sqlite" > "$work/field.csv"
cmp evidence/field.csv "$work/field.csv"
python3 tracebook.py locate "$work/field.sqlite" 2 100 1
python3 -m unittest discover -s tests -v
python3 tracebook.py audit "$work/field.sqlite" examples/sos4-prefix.sgy
