#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -v
result=$(mktemp)
trap 'rm -f "$result"' EXIT
python3 demo.py > "$result"
diff -u evidence/demo.json "$result"
echo "CLI demo matches evidence/demo.json"
python3 necklace.py window BOOKKEEPER 10740 10745 | diff -u evidence/window.jsonl -
