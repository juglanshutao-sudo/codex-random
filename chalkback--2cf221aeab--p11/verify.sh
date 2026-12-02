#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -m unittest -v test_chalkback
python3 chalkback.py debug examples/triangular.cb --script examples/lesson.cmd --export "$tmp/session.json" > "$tmp/lesson.jsonl"
cmp evidence/lesson.jsonl "$tmp/lesson.jsonl"
cmp evidence/lesson.json "$tmp/session.json"
python3 chalkback.py replay "$tmp/session.json"
python3 chalkback.py debug examples/triangular.cb --history 3 --script examples/rewind.cmd --export "$tmp/rewind.json" > "$tmp/rewind.jsonl"
cmp evidence/rewind.jsonl "$tmp/rewind.jsonl"
cmp evidence/rewind.json "$tmp/rewind.json"
python3 chalkback.py replay "$tmp/rewind.json"
