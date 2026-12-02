#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
node --check app.js
node tools/probe.cjs > "$scratch/v0.json"
cmp evidence/v0.json "$scratch/v0.json"
node tools/check.cjs
python tools/play.py "$scratch" > "$scratch/run.json"
cmp evidence/campaign.json "$scratch/campaign.json"
cat "$scratch/run.json"
