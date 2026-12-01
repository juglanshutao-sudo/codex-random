#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -m unittest -v
python3 probe.py > "$tmp/basis"
cmp evidence/basis.json "$tmp/basis"
python3 sample.py "$tmp/input.fits"
python3 relay.py inventory "$tmp/input.fits" > "$tmp/list"
cmp evidence/inventory.json "$tmp/list"
python3 relay.py cut "$tmp/input.fits" 5:2,4:2 "$tmp/cut.fits" --hdu 1 > "$tmp/proof"
cmp evidence/reverse.json "$tmp/proof"
python3 relay.py inventory "$tmp/cut.fits" > "$tmp/out"
if python3 relay.py cut "$tmp/input.fits" 1:2,9:90 "$tmp/bad" --hdu 1; then exit 1; fi
test ! -e "$tmp/bad"
