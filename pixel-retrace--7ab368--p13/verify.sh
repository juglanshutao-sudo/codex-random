#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
python3 experiments/feasibility.py > "$scratch/v0"
cmp evidence/v0.json "$scratch/v0"
python3 experiments/crosscheck.py > "$scratch/oracle"
cmp evidence/crosscheck.json "$scratch/oracle"
python3 retrace.py solve examples/lanterns.loom --want 9,2=b --json > "$scratch/solutions"
cmp evidence/lanterns-solutions.json "$scratch/solutions"
python3 retrace.py solve examples/lanterns.loom --want 9,2=b --pin 15,2 --pick fork/b --write "$scratch/new.loom" > "$scratch/pins"
cmp evidence/pinned.txt "$scratch/pins"
cmp evidence/lanterns-new.loom "$scratch/new.loom"
python3 retrace.py render "$scratch/new.loom" --svg "$scratch/after.svg"
cmp evidence/after.svg "$scratch/after.svg"
python3 retrace.py render examples/lanterns.loom --svg "$scratch/before.svg" > /dev/null
cmp evidence/before.svg "$scratch/before.svg"
python3 retrace.py trace examples/tide.loom 3,2 > "$scratch/trace"
cmp evidence/under-foam.json "$scratch/trace"
python3 retrace.py solve examples/lanterns.loom --want 9,2=b --pin 9,2 | grep -q 'conflicting constraints'
python3 retrace.py solve examples/lanterns.loom --want 0,7=b | grep -q 'background has no editable stamp'
if python3 retrace.py solve examples/seal.loom --want 99,0=n > /dev/null 2>&1; then exit 1; fi
if python3 retrace.py render examples/seal.loom --svg "$scratch/new.loom" > /dev/null 2>&1; then exit 1; fi
cmp evidence/lanterns-new.loom "$scratch/new.loom"
cat "$scratch/oracle"
