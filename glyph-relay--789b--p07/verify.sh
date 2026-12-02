#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT
sha256sum --quiet -c evidence/v4-sha256.txt
python tools/probe.py > "$tmpdir/v0.json"
cmp evidence/v0.json "$tmpdir/v0.json"
python verify.py
bash demo.sh "$tmpdir/reopened.json"
python tools/check_reopen.py
python tools/check_candidate_evidence.py
python tools/check_shape.py
python tools/shape_compare.py > "$tmpdir/gsublab.json"
python - "$tmpdir/gsublab.json" <<'PY'
import json,sys
with open(sys.argv[1], encoding='utf8') as stream:
    samples = json.load(stream)['measurements']
print('PASS same cmap / different shaping:', [(x['font'],x['measurement']['glyph_count']) for x in samples])
PY
