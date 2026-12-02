#!/bin/sh
# Run from any directory. Fresh outputs go to a private temporary directory.
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
python -B -m unittest discover -s tests -v
python -B run_heat.py generate drift --seed 6 --events 384 --out "$out/example.csv"
cmp "$out/example.csv" examples/drift.csv
python -B run_heat.py replay "$out/example.csv" --rows 4 --audit "$out/audit.jsonl" > "$out/result.json"
cmp "$out/audit.jsonl" examples/drift.audit.jsonl
cmp "$out/result.json" examples/drift.result.json
python -B run_heat.py experiment --jobs 3 --out "$out/grid.csv"
cmp "$out/grid.csv" results/grid.csv
python -B report.py "$out/grid.csv" > "$out/summary.md"
cmp "$out/summary.md" results/summary.md
python -B ablation.py "$out/grid.csv" "$out"
for item in ablation.csv ablation.md decision.json; do
  cmp "$out/$item" "results/$item"
done
echo 'Verified all 240 paired runs, summary, example input, query/merge log and final state.'
python -B bloom_study.py --jobs 3 --out "$out"
cmp "$out/bloom.csv" results/bloom.csv
cmp "$out/bloom.md" results/bloom.md
echo 'Verified all 216 filter-budget replays and paired sensitivity summary.'
