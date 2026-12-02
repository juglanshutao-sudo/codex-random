#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
python3 evidence/v0_probe.py > "$scratch/v0.txt"
diff -u evidence/v0.txt "$scratch/v0.txt"
python3 -m unittest discover -s tests -v
python3 unit_forge.py --json examples/tankless.uf > "$scratch/tankless.json"
diff -u evidence/tankless.json "$scratch/tankless.json"
python3 evidence/compare.py "$scratch/tankless.json"
python3 unit_forge.py examples/mixed-scales.uf
if python3 unit_forge.py examples/bad-load.uf > "$scratch/stdout" 2> "$scratch/diagnostic"; then
    exit 1
else
    [ "$?" -eq 1 ]
fi
test ! -s "$scratch/stdout"
diff -u evidence/bad-load.txt "$scratch/diagnostic"
python3 unit_forge.py examples/acceptance.uf > "$scratch/contracts.txt"
diff -u evidence/v3-contract.txt "$scratch/contracts.txt"
