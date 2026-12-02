#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT
python3 --version
python3 experiments/v0.py
python3 -m unittest discover -s tests -v
python3 stopstrip.py plan --base 2 --step 1 --bands 4 --out "$tmpdir/ilford.json"
python3 stopstrip.py sheet "$tmpdir/ilford.json"
python3 stopstrip.py card "$tmpdir/ilford.json" --out "$tmpdir/card.svg"
for record in ilford reversed interrupted; do
  echo "$record"
  python3 stopstrip.py audit "$tmpdir/ilford.json" "examples/$record.csv" --csv
done
if python3 stopstrip.py audit examples/ilford.json examples/invalid.csv; then
  exit 1
else
  test "$?" = 2
fi
python3 stopstrip.py card examples/thirds.json --out "$tmpdir/thirds.svg"
cmp examples/thirds.svg "$tmpdir/thirds.svg"
