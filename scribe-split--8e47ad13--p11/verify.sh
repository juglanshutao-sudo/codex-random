#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 tests/probe.py > "$work/probe.json"
cmp evidence/probe.json "$work/probe.json"
python3 -m unittest discover -s tests
python3 scribe.py train data/train.json "$work/model.json"
python3 scribe.py analyze "$work/model.json" data/manuscript.txt "$work/case.json"
python3 scribe.py show "$work/case.json" --priority > "$work/queue"
cmp evidence/queue.txt "$work/queue"
python3 scribe.py revise "$work/case.json" 3 Madison --reason "Compared with the credited text of essay 38." --out "$work/review.json"
python3 scribe.py export "$work/review.json" > "$work/review.tsv"
cmp evidence/review.tsv "$work/review.tsv"
python3 scribe.py revise "$work/review.json" 4 '?' --reason "Recheck source for close scoring paragraph." --out "$work/unresolved"
python3 scribe.py export "$work/unresolved" > "$work/pending.tsv"
python3 scribe.py revise "$work/unresolved" 4 Madison --reason "Verified source essay 38." --out "$work/resolved"
python3 - "$work" <<'PYTEST'
import csv,json,sys
from pathlib import Path
work=Path(sys.argv[1])
with (work/'pending.tsv').open() as f:
    r=list(csv.DictReader(f,delimiter='\t'))[-1]
assert r['reviewed_author']=='?' and r['change_before']==''
entry=json.loads((work/'resolved').read_text())['paragraphs'][-1]
assert entry['model_author']=='Madison' and [r['author'] for r in entry['revisions']]==['?','Madison']
PYTEST
python3 evaluate.py data/train.json data/held.json > "$work/evaluation.json"
cmp evidence/evaluation.json "$work/evaluation.json"
if python3 scribe.py revise "$work/case.json" 0 Madison --reason x --out "$work/bad"; then exit 1; fi
test ! -e "$work/bad"
echo 'Verified training, inference, correction, export and held-out evaluation.'
python3 scribe.py show "$work/unresolved" --priority > "$work/revised-queue"
grep -F 'Model assignment Madison; editor decision ?' "$work/revised-queue" >/dev/null
python3 - "$work/model.json" "$work/old-model.json" <<'PYTEST'
import json, sys
m=json.load(open(sys.argv[1])); m["counts"]["?"]=m["counts"].pop("Madison")
with open(sys.argv[2],"w") as f: json.dump(m,f)
PYTEST
if python3 scribe.py analyze "$work/old-model.json" data/manuscript.txt "$work/collision"; then exit 1; fi
test ! -e "$work/collision"
