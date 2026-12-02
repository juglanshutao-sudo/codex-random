#!/bin/sh
set -eu
project=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT HUP INT TERM
export PYTHONDONTWRITEBYTECODE=1
cd "$project"
python -m unittest -v test_field
python field.py > "$build/probe.txt"
cmp "$build/probe.txt" evidence/probe.txt
python print_edition.py --out "$build/run"
python - "$build/run" <<'PY'
from pathlib import Path
import sys,json
from PIL import Image, ImageChops
a,b=Path(sys.argv[1]),Path('edition')
for old in sorted(b.glob('*.png')):
    with Image.open(old) as x, Image.open(a/old.name) as y:
        assert x.size == y.size and ImageChops.difference(x.convert('RGB'),y.convert('RGB')).getbbox() is None, old.name
for data in ('counts.json','orbits.json'):
    assert json.loads((a/data).read_text())==json.loads((b/data).read_text())
assert (a/'index.html').read_bytes()==(b/'index.html').read_bytes()
print('Verified three plates, masks, print sheet, counts, and reading room.')
PY
