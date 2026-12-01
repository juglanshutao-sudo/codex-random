#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B -m unittest discover -s tests -v
sha256sum -c examples/SHA256SUMS
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 experiments/probe.py > "$work/offline-probe.txt"
python3 kinship.py path examples/harbor.ged LIN JO > "$work/harbor.txt"
python3 kinship.py path examples/mixed.ged C U > "$work/v3-adoption.txt"
python3 kinship.py audit examples/broken.ged > "$work/broken.txt"
python3 kinship.py path examples/mixed.ged C SIB --limit 1 --json > "$work/limited.json"
python3 experiments/source_coverage.py > "$work/v3-source-coverage.txt"
for name in offline-probe.txt harbor.txt v3-adoption.txt broken.txt limited.json v3-source-coverage.txt
do
  cmp "evidence/$name" "$work/$name"
done
echo "Verified original bytes and six regenerated reports."
