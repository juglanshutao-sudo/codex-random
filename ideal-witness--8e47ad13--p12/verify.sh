#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 evidence/v0_probe.py > "$tmp/probe"
cmp evidence/v0.txt "$tmp/probe"
python3 -m unittest -v
for id in member nonmember sage-lift; do
  python3 witness.py prove "examples/$id.json" -o "$tmp/$id.proof.json"
  cmp "$tmp/$id.proof.json" "examples/$id.proof.json"
  python3 witness.py check "examples/$id.json" "$tmp/$id.proof.json"
done
python3 evidence/compact.py > "$tmp/compact"
cmp evidence/compact.tsv "$tmp/compact"
