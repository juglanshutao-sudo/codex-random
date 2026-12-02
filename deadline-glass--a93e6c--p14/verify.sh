#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 --version
python3 -B tests/tick_model.py > "$tmp/v0.txt"
diff -u evidence/v0.txt "$tmp/v0.txt"
python3 -B -m unittest discover -s tests -v
python3 -B glass.py compare examples/uppsala.json
python3 -B glass.py run examples/uppsala.json --policy fp --horizon 9 --out "$tmp/trace.json"
cmp evidence/uppsala-fp-h9.json "$tmp/trace.json"
python3 -B glass.py replay "$tmp/trace.json" --from 5 --to 8
python3 -B glass.py at "$tmp/trace.json" 7
python3 -B glass.py explain "$tmp/trace.json"
python3 -B glass.py jobs "$tmp/trace.json" --task B
python3 -B glass.py run examples/dresden.json --policy edf
python3 -B glass.py compare examples/backlog.json
python3 -B glass.py run examples/review-offsets.json --policy fp --out "$tmp/review.json"
cmp evidence/review-fp-h13.json "$tmp/review.json"
python3 -B glass.py audit "$tmp/review.json" > "$tmp/audit.txt"
diff -u evidence/v2-audit.txt "$tmp/audit.txt"
cat "$tmp/audit.txt"
python3 -B glass.py pressure examples/review-offsets.json --through 4
python3 -B glass.py pressure examples/review-offsets.json
python3 -B glass.py pressure examples/uppsala.json
python3 -B glass.py budget examples/dresden.json --task T3
python3 -B glass.py budget examples/dresden-thirds.json --task T3
