#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
python3 -m unittest discover -s tests -v
python3 tfmpairs.py trace samples/cmr10.tfm A V > "$scratch/AV.txt"
cmp "$scratch/AV.txt" evidence/AV.txt
python3 tfmpairs.py pairs samples/cmr10.tfm > "$scratch/pairs.csv"
cmp "$scratch/pairs.csv" evidence/cmr10-pairs.csv
if command -v tex >/dev/null; then
    TEXFONTS="$PWD/samples:" tex -interaction=batchmode -output-directory="$scratch" evidence/probe.tex >/dev/null
    grep -q 'KERN AV = -116509sp. KERN ka = -58254sp.' "$scratch/probe.log"
    echo 'TeX 16 pt box-width oracle: AV and ka agree.'
else
    echo 'TeX is optional and unavailable; raw references checked from bundled evidence.'
fi
