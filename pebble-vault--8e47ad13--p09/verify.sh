#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT
python3 evidence/probe.py > "$tmpdir/probe.txt"
cmp evidence/probe.txt "$tmpdir/probe.txt"
python3 build.py --out "$tmpdir"
cmp index.html "$tmpdir/index.html"
for id in 01 02 03 04; do
  cmp "proofs/$id.json" "$tmpdir/proofs/$id.json"
  python3 vault.py solve "$id" > "$tmpdir/proof.json"
  python3 vault.py replay "$tmpdir/proof.json" | tail -1
done
if python3 vault.py solve 03 --capacity 2 > "$tmpdir/out" 2>&1; then exit 1; fi
grep -q 'no solution' "$tmpdir/out"
python3 vault.py coach 04 '+A +B +C -A' > "$tmpdir/hint.json"
python3 - "$tmpdir/hint.json" <<'CHECK'
import json,sys
assert json.load(open(sys.argv[1])) == dict(occupied='BC',steps=4,remaining=15,next_move='+A',extra_steps=2)
CHECK
python3 -m unittest -v
python3 - <<'PY'
from pathlib import Path
import re
pdf=Path('campaign.pdf').read_bytes()
assert pdf.startswith(b'%PDF-') and len(re.findall(rb'/Type /Page\b', pdf))==4
print('Four PDF pages. HTML and four proofs rebuild identically.')
PY
