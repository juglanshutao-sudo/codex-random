#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
sha256sum -c evidence/v3/source.sha256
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
assert actual == structural("evidence/benchmark.json") == structural("evidence/v3/benchmark.json")
print("Verified 512 exhaustive two-variable formulas, 500 seeded formulas, 13 named boundaries, 10 certificate mutations, CLI recovery and", len(actual), "benchmark families/sizes.")
PY
python3 certificate_io_test.py > "$work/ambiguity.txt"
cmp "$work/ambiguity.txt" evidence/v3/ambiguity-after.txt
python3 propagation_test.py > "$work/propagation.json"
cmp "$work/propagation.json" evidence/v3/propagation-test.json
python3 unit_study.py --sizes 300 600 1200 10000 --repeats 1 > "$work/units.json"
python3 - "$work/units.json" <<'PY'
import json, sys
from pathlib import Path
def load(path):
    return json.loads(Path(path).read_text())
def structure(study):
    keys = ["family","variables","source_sha256","models","units"]
    return [tuple(row[k] for k in keys) for row in study["measurements"]]
base = Path("evidence/v3")
old, new, large = [load(base / s) for s in ("units-before.json","units-after.json","units-10000.json")]
actual = load(sys.argv[1])
assert structure(old) == structure(new)
assert structure(actual) == structure(new) + structure(large)
assert actual["source"] == new["source"] == large["source"]
print("V1 proof reopened, four ambiguous JSON keys and four unjustified propagation traces rejected. Replayed 12 fixed unit workloads through 10000 variables.")
PY
