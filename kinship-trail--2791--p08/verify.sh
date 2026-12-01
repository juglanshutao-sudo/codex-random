#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B -m unittest discover -s tests -v
sha256sum -c examples/SHA256SUMS
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 experiments/probe.py > "$work/v0.txt"
python3 kinship.py path examples/upstream/remarriage2.ged I1 I2 > "$work/remarriage.txt"
python3 kinship.py path examples/mixed.ged C U > "$work/adoption.txt"
python3 kinship.py audit examples/broken.ged > "$work/broken.txt"
python3 kinship.py path examples/mixed.ged C SIB --limit 1 --json > "$work/limited.json"
for name in v0.txt remarriage.txt adoption.txt broken.txt limited.json
do
  cmp "evidence/$name" "$work/$name"
done
echo "Verified original bytes and five regenerated reports."
