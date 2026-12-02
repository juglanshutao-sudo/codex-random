#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
sha256sum -c evidence/source.sha256
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 evidence/v0_probe.py > "$work/v0.json"
cmp "$work/v0.json" evidence/v0.json
python3 validate.py > "$work/validation.json"
cmp "$work/validation.json" evidence/validation.json
python3 component_count.py count examples/profile.cnf -o "$work/profile.json"
cmp "$work/profile.json" evidence/profile.json
python3 component_count.py check examples/profile.cnf "$work/profile.json"
python3 benchmark.py > "$work/bench.json"
python3 - "$work/bench.json" <<'PY'
import json, sys
def structural(path):
    out = json.load(open(path))["workloads"]
    for case in out:
        for run in case["runs"]:
            assert all(t >= 0 for t in run.pop("samples_ms"))
            run.pop("median_ms")
    return out
actual = structural(sys.argv[1])
assert actual == structural("evidence/benchmark.json")
print("Verified 512 exhaustive two-variable formulas, 500 seeded formulas, 13 named boundaries, 10 certificate mutations, CLI recovery and", len(actual), "benchmark families/sizes.")
PY
