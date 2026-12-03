#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
out=${1:-$(mktemp -d "${TMPDIR:-/tmp}/boundary-twins-demo-XXXXXX")}
mkdir -p "$out"
sample=examples/rp1810-02.geometry.gbxml
echo "1. 公开样例两种几何表达"
python3 twins.py scan "$sample" --surface aim0194
echo "2. 注入一处错邻、一处漏邻，导出复核清单"
python3 scripts/make_variant.py "$sample" "$out/fault.gbxml"
python3 twins.py scan "$out/fault.gbxml" --issues --json "$out/fault.json" --csv "$out/fault.csv"
echo "3. 从 JSON 重开虚拟分隔面的诊断"
python3 twins.py show "$out/fault.json" --surface aim0194
python3 - "$out" <<'PY'
import csv, json, sys
from pathlib import Path
path = Path(sys.argv[1])
report = json.loads((path/"fault.json").read_text())
by_id = {r["surface"]:r["status"] for r in report["surfaces"]}
assert by_id["aim0138"] == "wrong_neighbor" and by_id["aim0194"] == "missing_neighbor"
with (path/"fault.csv").open(newline="") as f:
    records = list(csv.DictReader(f))
assert len(records) == 15
print("已回读 CSV，15 行。请比较 aim0138 与 aim0194 的 declared、geometry_rooms。")
PY
echo "报告目录 $out"
