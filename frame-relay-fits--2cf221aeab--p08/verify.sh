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
if python3 -c 'from ctypes.util import find_library; import sys; sys.exit(not find_library("cfitsio"))'; then
    python3 native_check.py > "$tmp/native"
    cmp evidence/cfitsio.json "$tmp/native"
else
    echo "CFITSIO interoperability skipped: shared library unavailable" >&2
fi
