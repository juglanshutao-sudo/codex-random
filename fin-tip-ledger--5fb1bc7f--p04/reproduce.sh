#!/bin/sh
set -eu
if [ "$#" -ne 1 ]; then
    echo "用法：sh reproduce.sh 新目录" >&2
    exit 2
fi
mkdir "$1"
out=$(cd "$1" && pwd)
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
set -x
python3 --version
python3 v0_probe.py
python3 ledger.py solve examples/pin.json --out "$out/pin"
python3 ledger.py replay "$out/pin"
python3 ledger.py solve examples/plate.json --out "$out/plate"
python3 ledger.py replay "$out/plate"
python3 - "$out/pin/case.json" "$out/insulated.json" <<'PY'
import json, sys
from pathlib import Path
case = json.loads(Path(sys.argv[1]).read_text())
case["h_tip_W_m2K"] = 0
Path(sys.argv[2]).write_text(json.dumps(case,indent=2))
PY
python3 ledger.py solve "$out/insulated.json" --out "$out/insulated"
python3 ledger.py replay "$out/insulated"
python3 ledger.py sweep --out "$out/sweep"
python3 ledger.py replay "$out/sweep"
python3 test_ledger.py
python3 ledger.py bounds examples/cold.json --out "$out/cold-bounds"
python3 ledger.py replay "$out/cold-bounds"
python3 ledger.py band examples/cold.json --tolerance 0.01 --out "$out/cold-band"
python3 ledger.py replay "$out/cold-band"
python3 -m unittest -v test_boundary test_band
python3 evidence/v3/validation.py "$out/interval-check.csv"
