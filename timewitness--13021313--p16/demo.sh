#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 examples/release_network.py > "$work/release.json"
cmp "$work/release.json" examples/release.json
for case in press release v0-cycle; do
    python3 timewitness.py solve "examples/$case.json" > "$work/$case.json"
    cat "$work/$case.json"
    python3 timewitness.py verify "examples/$case.json" "$work/$case.json"
done
for query in 'proof min' 'proof max' 'dock max' 'archive max' 'shore min'; do
    set -- $query
    python3 timewitness.py explain examples/parallel.json "$1" "$2" > "$work/bound.json"
    cat "$work/bound.json"
    python3 timewitness.py verify examples/parallel.json "$work/bound.json"
done
