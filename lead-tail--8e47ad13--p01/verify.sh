#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
python3 -m unittest -v test_leadtail
python3 spike.py > "$work/spike.txt"
diff -u evidence/v0.txt "$work/spike.txt"
python3 leadtail.py example.json "$work/study"
diff -ru evidence/study "$work/study"
python3 envelope.py example.json "$work/envelope.csv" --days 2 8
diff -u evidence/envelope.csv "$work/envelope.csv"
python3 envelope.py example.json "$work/envelope-wide.csv" --days 0 12
diff -u evidence/envelope-wide.csv "$work/envelope-wide.csv"
