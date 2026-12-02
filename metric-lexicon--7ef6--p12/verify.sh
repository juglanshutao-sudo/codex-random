#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

node --check lexicon.mjs
node --check metric-lexicon.mjs
node evidence/v0-pruning.mjs > "$work/v0.json"
cmp evidence/v0-raw.json "$work/v0.json"
node tests/contract.test.mjs
node tests/review.test.mjs
node tests/oracle.mjs
node tests/dense.mjs
bash examples/demo.sh > "$work/demo.txt"
printf 'V0 probe, CLI and review checks, exhaustive oracle, dense Han fixture, and CLI demo passed.\n'
