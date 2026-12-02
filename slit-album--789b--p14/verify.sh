#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
python evidence/v0/slit_probe.py > "$stage/v0.json"
cmp "$stage/v0.json" evidence/v0/result.json
python album.py example/breach.json "$stage/edition"
python proof.py example/breach.json "$stage/edition" "$stage/proof"
diff -rq evidence/v1/edition "$stage/edition"
diff -rq -x registration.csv evidence/v1/proof "$stage/proof"
cmp evidence/registration.csv "$stage/proof/registration.csv"
python - "$stage/proof/registration.csv" <<'PYTEST'
import csv,sys
rows=list(csv.DictReader(open(sys.argv[1])))
assert len(rows)==90
for row in rows:
    if float(row["film_scale"]) == 1:
        assert abs(float(row["off_phase_fraction"]) - abs(float(row["offset_mm"]))/0.5) < 0.0001
print("All 30 nominal-scale aperture overlaps agree with the analytical rectangular slit solution.")
PYTEST
python regress.py
