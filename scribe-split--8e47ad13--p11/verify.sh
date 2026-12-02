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
python3 scribe.py show "$work/case.json"
python3 scribe.py revise "$work/case.json" 3 Madison --reason "Compared with the credited text of essay 38." --out "$work/review.json"
python3 scribe.py export "$work/review.json" > "$work/review.tsv"
cmp evidence/review.tsv "$work/review.tsv"
python3 evaluate.py data/train.json data/held.json > "$work/evaluation.json"
cmp evidence/evaluation.json "$work/evaluation.json"
if python3 scribe.py revise "$work/case.json" 0 Madison --reason x --out "$work/bad"; then exit 1; fi
test ! -e "$work/bad"
echo 'Verified training, inference, correction, export and held-out evaluation.'
