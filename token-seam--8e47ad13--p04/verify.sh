#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT HUP INT TERM
python3 -m unittest -q
python3 probe.py > "$work/probe"
cmp "$work/probe" evidence/probe.txt
for method in full seam hybrid; do
    python3 cli.py align --method "$method" examples/before.txt examples/after.txt > "$work/$method.json"
    python3 cli.py replay examples/before.txt "$work/$method.json" > "$work/$method.out"
done
cmp "$work/full.out" "$work/seam.out"
cmp "$work/full.out" "$work/hybrid.out"
python3 cli.py align --method hybrid --leaf-cells 64 examples/before.txt examples/after.txt > "$work/hybrid64.json"
python3 cli.py replay examples/before.txt "$work/hybrid64.json" > "$work/hybrid64.out"
cmp "$work/full.out" "$work/hybrid64.out"
cmp "$work/seam.json" examples/seam.json
if python3 cli.py replay examples/after.txt examples/seam.json > "$work/bad" 2> "$work/error"; then
    echo 'unrelated source accepted' >&2
    exit 1
fi
grep -q 'source mismatch' "$work/error"
python3 benchmark.py summary evidence/raw.csv > "$work/summary"
cmp "$work/summary" evidence/summary.csv
python3 leaf_study.py summary evidence/leaves.csv > "$work/leaves"
cmp "$work/leaves" evidence/leaf-summary.csv
python3 verify_evidence.py "$work/seam.out"
python3 benchmark.py run --sizes 8 --seeds 11 --repeats 1 > "$work/smoke.csv"
python3 benchmark.py summary "$work/smoke.csv" > "$work/smoke-summary.csv"
test "$(wc -l < "$work/smoke-summary.csv")" -eq 5
