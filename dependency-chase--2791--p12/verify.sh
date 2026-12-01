#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 --version
python3 -m unittest discover -s tests -v
python3 research/probe.py
python3 research/crosscheck.py
for spec in constant enrollment indirect lossy neither textbook
do
    python3 main.py analyze "examples/$spec.json" --json | python3 main.py replay "examples/$spec.json" -
done
python3 main.py instance examples/lossy.json examples/lossy-rows.json
