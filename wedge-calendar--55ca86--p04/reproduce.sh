#!/bin/sh
set -eu
out=${1:?usage: sh reproduce.sh OUTPUT_DIRECTORY}
mkdir -p "$out"
out=$(cd "$out" && pwd)
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 versions/v0/experiment.py > "$out/exact.json"
python3 wedge.py inspect demo/service.json --mask 'A shutdown' > "$out/inspection.json"
python3 wedge.py inspect demo/counterexample.json --mask alias > "$out/alias.json"
python3 wedge.py inspect demo/counterexample.json --mask 'absent period' > "$out/absent-period.json"
python3 wedge.py search demo/service.json --csv "$out/schedules.csv" > "$out/ranking.json"
python3 study.py --out "$out"
python3 verify.py > "$out/verification.txt"
cat "$out/verification.txt"
python3 review_checks.py --out "$out"
python3 stress.py demo/service.json --out "$out" > "$out/stress-run.json"
python3 audit_stress.py "$out"
