"""Run after rebuilding rerun, rerun-diagnostics, rerun-frozen and rerun-shifts."""
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

for name, target in [("main","rerun"),("diagnostics","rerun-diagnostics"),("frozen","rerun-frozen"),("shifts","rerun-shifts")]:
    for old in (Path("evidence") / name).iterdir():
        assert old.read_bytes() == (Path(target) / old.name).read_bytes(), old
def rows(path):
    with gzip.open(path, "rt") as stream:
        return list(csv.DictReader(stream))
joint, matched = defaultdict(list), defaultdict(list)
for row in rows("rerun-diagnostics/diagnostic-frames.csv.gz"):
    clip, e = row["clip_id"], int(row["event"])
    def loss(name):
        return (float(row["p_"+name]) - e)**2
    joint[clip].append(loss("ordinary") - loss("joint"))
    if row["support_1_to_7"] == "1":
        matched[clip].append(loss("matched_mixed") - loss("matched_odd"))
for key, table in [("joint_increment",joint),("matched_orders",matched)]:
    value = mean(mean(g) for g in table.values())
    assert abs(value - json.loads(Path("rerun-diagnostics/diagnostics.json").read_text())["comparisons"][key]["improvement"]) < 1e-9
    print(key, len(table), sum(map(len,table.values())), value)
unit = defaultdict(lambda: defaultdict(lambda: [[], []]))
event_counts = defaultdict(int)
for row in rows("rerun-shifts/shift-frames.csv.gz"):
    u, c = row["unit_id"], row["condition"]
    ratio = float(row["estimate_hz"])/float(row["f0"])
    width = 2**(1/24)
    e = int(2/width < ratio < 2*width or .5/width < ratio < .5*width)
    assert e == int(row["event"])
    event_counts[c] += e
    for i, model in enumerate(("ordinary","odd")):
        unit[u][c][i].append((float(row["p_"+model])-e)**2)
conditions = ["known_white","known_pink","interpolated_white","interpolated_pink"]
ref = json.loads(Path("rerun-shifts/shifts.json").read_text())
assert len(unit) == 576 and all(set(g)==set(conditions) for g in unit.values())
for c in conditions:
    assert all(len(g[c][0]) == len(g[c][1]) == 9 for g in unit.values())
    diff = mean(mean(g[c][0])-mean(g[c][1]) for g in unit.values())
    assert abs(diff - ref["conditions"][c]["ordinary_minus_odd"]) < 1e-9
    print(c, event_counts[c], diff)
for i, model in enumerate(("ordinary","odd")):
    deltas = [mean(g["known_pink"][i])-mean(g["known_white"][i]) for g in unit.values()]
    print(model,"known-pitch pink-minus-white",mean(deltas),"unit",list(unit)[deltas.index(min(deltas))],"change",min(deltas))
