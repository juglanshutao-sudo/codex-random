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
echo "4. 比较整面复制、部分重叠和合法接缝"
for mode in duplicate partial seam; do
    python3 scripts/make_variant.py "$sample" "$out/$mode.gbxml" --fault "$mode"
    python3 twins.py scan "$out/$mode.gbxml" --surface aim0194-copy --json "$out/$mode.json" --csv "$out/$mode.csv"
    python3 twins.py show "$out/$mode.json" --surface aim0194-copy > "$out/$mode.reopened.txt"
done
python3 - "$out" <<'PYEND'
import csv, json, sys
from pathlib import Path
out = Path(sys.argv[1])
for mode, expected in (("duplicate",9.290304),("partial",4.645152),("seam",0)):
    report = json.loads((out/f"{mode}.json").read_text())
    totals = report["exchange_area"]
    assert abs(totals["repeated_m2"]-expected) < 1e-8
    assert abs(totals["unique_m2"]-9.290304) < 1e-8
    with (out/f"{mode}.csv").open(newline="") as f:
        row = next(r for r in csv.DictReader(f) if r["surface"]=="aim0194-copy")
    assert json.loads(row["exchange_overlaps"]) == report["exchange_overlaps"]
    assert "去重后 9.290304" in (out/f"{mode}.reopened.txt").read_text()
print("三份 JSON、CSV 和重开输出的交换面诊断均已核对。")
PYEND
echo "报告目录 $out"
