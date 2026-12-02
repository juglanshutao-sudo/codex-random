#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT
python3 evidence/v0.py > "$tmpdir/v0.txt"
diff -u evidence/v0.txt "$tmpdir/v0.txt"
python3 -m unittest discover -s tests -v
python3 passport.py samples/sage-module.json > "$tmpdir/certificate.json"
diff -u evidence/sage-module.json "$tmpdir/certificate.json"
python3 check.py samples/sage-module.json "$tmpdir/certificate.json"
python3 passport.py samples/off-line.json > "$tmpdir/line.json"
diff -u evidence/off-line.json "$tmpdir/line.json"
python3 check.py samples/off-line.json "$tmpdir/line.json"
echo 'Signed elimination probe and both saved passports reproduced and checked.'
