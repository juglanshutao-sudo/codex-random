#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
python3 --version
python3 v0/probe.py > "$out/v0.json"
cmp evidence/v0.json "$out/v0.json"
python3 examples/logan/extract_visits.py > "$out/visits.csv"
cmp examples/logan/visits.csv "$out/visits.csv"
for model in expanded base; do
    python3 rating_reach.py run "examples/logan/$model.json" "$out/visits.csv" "$out/$model.json"
    python3 rating_reach.py verify "examples/logan/$model.json" "$out/visits.csv" "evidence/logan-$model.json"
done
python3 rating_reach.py verify examples/logan/sensor.json examples/logan/simulated-sensor.csv evidence/logan-sensor.json
python3 rating_reach.py verify examples/bench/periods.json examples/bench/visits.csv evidence/bench.json
python3 rating_reach.py csv "$out/expanded.json" "$out/ledger.csv"
cmp "$out/ledger.csv" evidence/logan.csv
python3 rating_reach.py compare examples/logan/expanded.json examples/logan/base.json 2026-09-08T22:41:02Z "$out/nodes.json"
cmp "$out/nodes.json" evidence/v3/logan.json
python3 rating_reach.py csv "$out/nodes.json" "$out/nodes.csv"
cmp "$out/nodes.csv" evidence/v3/logan.csv
python3 -m unittest discover -s tests -v
