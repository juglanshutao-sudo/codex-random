#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
python evidence/v0/slit_probe.py > "$stage/v0.json"
cmp "$stage/v0.json" evidence/v0/result.json
python album.py example/breach.json "$stage/edition"
python proof.py example/breach.json "$stage/edition" "$stage/proof"
diff -rq evidence/v1/edition "$stage/edition"
diff -rq evidence/v1/proof "$stage/proof"
python regress.py
