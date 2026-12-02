#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

node lexicon.mjs build --lexicon examples/studio.tsv --output "$work/studio.json" > "$work/build.json"
node lexicon.mjs query --lexicon examples/studio.tsv --word slp --radius 1 --limit 1 --trace > "$work/direct.json"
node lexicon.mjs query --index "$work/studio.json" --word slp --radius 1 --limit 1 --trace > "$work/reloaded.json"
cmp "$work/direct.json" "$work/reloaded.json"
cat "$work/reloaded.json"
node lexicon.mjs batch --index "$work/studio.json" --queries examples/queries.jsonl
