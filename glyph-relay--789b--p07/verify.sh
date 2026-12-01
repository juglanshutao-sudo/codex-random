#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT
python tools/probe.py > "$tmpdir/v0.json"
cmp evidence/v0.json "$tmpdir/v0.json"
python verify.py
bash demo.sh "$tmpdir/reopened.json"
