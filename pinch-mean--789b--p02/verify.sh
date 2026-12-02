#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
scratch_dir=$(mktemp -d)
trap 'rm -rf "$scratch_dir"' EXIT
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$scratch_dir/mpl" XDG_CACHE_HOME="$scratch_dir/cache"
sha256sum -c evidence/v0/source.sha256
sha256sum -c evidence/v3/source.sha256
python3 probe.py > "$scratch_dir/roundoff.csv"
cmp "$scratch_dir/roundoff.csv" evidence/v0/roundoff.csv
python3 experiment.py study --out "$scratch_dir/run"
python3 verify_results.py "$scratch_dir/run"
python3 verify_results.py evidence/v1
python3 experiment.py case --segments examples/zones.csv --cells 256 --profile "$scratch_dir/zone.csv" > "$scratch_dir/summary.json"
cmp "$scratch_dir/zone.csv" "$scratch_dir/run/profile-zones.csv"
python3 - "$scratch_dir/summary.json" <<'PY'
import sys,json
with open(sys.argv[1]) as f:
    r = json.load(f)
assert r["UA_W_K"] == 2000 and r["cells"] == 256
PY
if python3 experiment.py case --ch 0 > "$scratch_dir/rejected.json" 2> "$scratch_dir/err"; then
    exit 1
fi
test ! -s "$scratch_dir/rejected.json"
cat "$scratch_dir/err"

python3 check_extreme.py
