#!/bin/sh
# Run offline from a checkout containing the fixed baseline commit.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
project=$(dirname -- "$here")
repo=$(git -C "$project" rev-parse --show-toplevel)
base=2cb25abb990d5c673b575d37a2c48078cc350a00
tree=c8c8f01e8a623c8c37af98f43e666014ab44a53b
baseline_project="$base:gesture-folio--003c--p08"
test "$(git -C "$project" rev-parse "$baseline_project")" = "$tree"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' 0
mkdir "$tmp/base"
git -C "$repo" archive "$baseline_project" -o "$tmp/base.tar"
tar -xf "$tmp/base.tar" -C "$tmp/base"
(cd "$tmp/base" && python3 -B -m unittest -q)
(cd "$project" && python3 -B -m unittest -q)
python3 -B "$here/receipt.py" --baseline-project "$tmp/base" --candidate-project "$project" > "$tmp/receipt.json"
diff -u "$here/receipt.json" "$tmp/receipt.json"
echo "Synthetic protocol receipt matches the archived result."
