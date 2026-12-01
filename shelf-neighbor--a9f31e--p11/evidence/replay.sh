#!/bin/sh
# Run from the project directory. Argument is the external source CSV.
set -eu
source_csv=$1
shift
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 shelf.py convert "$source_csv" "$work/events.csv" >&2
python3 shelf.py fit "$work/events.csv" "$work/model.json" --cutoff 2024-01-01 >&2
python3 shelf.py evaluate "$work/model.json" "$work/events.csv" -k 10 "$@"
