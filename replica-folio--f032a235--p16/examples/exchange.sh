#!/bin/sh
# Run from project root. Every CLI invocation reopens a real on-disk replica.
set -eu
out=${1:?usage: sh examples/exchange.sh NEW_OUTPUT_DIRECTORY}
mkdir "$out"
export PYTHONDONTWRITEBYTECODE=1
folio() { python3 -m folio "$@"; }
folio new "$out/lin.json" --actor lin --doc harbor-notes --text 甲乙
folio fork "$out/lin.json" "$out/mei.json" --actor mei
folio vector "$out/lin.json" > "$out/base-vector.json"
folio export "$out/lin.json" > "$out/base-log.json"
folio insert "$out/lin.json" 1 林
folio delete "$out/lin.json" 2 1
folio insert "$out/mei.json" 1 梅
folio delete "$out/mei.json" 2 1
folio export "$out/lin.json" --since "$out/base-vector.json" > "$out/lin-delta.json"
folio export "$out/mei.json" --since "$out/base-vector.json" > "$out/mei-delta.json"
folio import "$out/lin.json" "$out/mei-delta.json"
folio import "$out/mei.json" "$out/lin-delta.json"
folio import "$out/lin.json" "$out/mei-delta.json"
folio text "$out/lin.json" > "$out/merged.txt"
folio text "$out/mei.json" > "$out/second.txt"
cmp "$out/merged.txt" "$out/second.txt"
folio inspect "$out/lin.json" > "$out/inspection.json"
folio new "$out/witness.json" --actor witness --doc harbor-notes
folio import "$out/witness.json" "$out/mei-delta.json"
folio inspect "$out/witness.json" > "$out/before-seed.json"
folio import "$out/witness.json" "$out/lin-delta.json"
folio import "$out/witness.json" "$out/base-log.json"
folio text "$out/witness.json" > "$out/witness.txt"
cmp "$out/merged.txt" "$out/witness.txt"
python3 - "$out" <<'PY'
import json, sys
from pathlib import Path
out = Path(sys.argv[1])
first = json.loads((out / "before-seed.json").read_text())
final = json.loads((out / "inspection.json").read_text())
assert first["version"] == {} and len(first["pending"]) == 2
assert final["text"] == "甲梅林"
print("before seed:", len(first["pending"]), "pending operations; version", first["version"])
print("after exchange:", final["text"])
print("integrated:", final["version"], "| tombstones:", sum(n["deleted"] for n in final["nodes"]))
PY
