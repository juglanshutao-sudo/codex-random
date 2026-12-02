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
python3 chalkback.py debug examples/corrected.cb --script examples/finish.cmd --export "$tmp/corrected.json" > "$tmp/corrected.jsonl"
cmp evidence/corrected.json "$tmp/corrected.json"
python3 chalkback.py compare "$tmp/session.json" "$tmp/corrected.json" total > "$tmp/difference.json"
cmp evidence/comparison.json "$tmp/difference.json"
python3 chalkback.py inspect "$tmp/session.json" 11 > "$tmp/left.json"
python3 chalkback.py inspect "$tmp/corrected.json" 9 > "$tmp/right.json"
python3 - "$tmp" <<'PY'
from pathlib import Path
import json
import sys
for filename, value in [('left', 5), ('right', 4)]:
    data = json.loads((Path(sys.argv[1]) / (filename + '.json')).read_text())
    assert data['state']['stack'] == [value] and data['state']['variables']['total'] == 0
PY
python3 chalkback.py compare "$tmp/session.json" "$tmp/corrected.json" total --context 3 > "$tmp/paired.json"
cmp evidence/paired-context.json "$tmp/paired.json"
