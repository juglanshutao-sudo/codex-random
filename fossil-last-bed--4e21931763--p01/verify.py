"""Check preserved outputs, user-visible failures and model invariants."""
from pathlib import Path
from collections import Counter
import csv
import gzip
import json
import math
import subprocess
import sys
import tempfile

from lastbed import Profile, analyze, bounds
from study import draw

root = Path(__file__).parent
with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    def cli(fossils, *options):
        return subprocess.run([sys.executable, str(root/"lastbed.py"), str(root/"data/effort.csv"),
                               str(fossils), *map(str, options)], capture_output=True, text=True)
    out = tmp/"result.json"
    assert cli(root/"data/fossils.csv", "--out", out).returncode == 0
    assert json.loads(out.read_text()) == json.loads((root/"evidence/section.json").read_text())
    assert json.loads(cli(root/"data/empty.csv").stdout)["status"] == "empty"
    bad = tmp/"bad.csv"
    for contents in ("height_m\nNaN\n", "height_m\n130\n", "height_m\n3\n3\n","z\n1\n"):
        bad.write_text(contents)
        assert cli(bad,"--out",out).returncode == 2
    assert cli(root/"data/fossils.csv","--out",out).returncode == 0
    assert json.loads(out.read_text())["n"] == 8

for name, expected in (("tiny-finite", {"status":"finite","from_m":41.0,"to_m":41.0}),
                       ("tiny-beyond", {"status":"beyond","from_m":101.0,"to_m":None})):
    output = subprocess.check_output([sys.executable, str(root/"lastbed.py"), str(root/"data/tiny-tail.csv"),
                                      str(root/f"data/{name}.csv"), "--alpha", ".5"], text=True)
    result = json.loads(output)
    assert result["upper"]["effort"] == expected
    assert result == json.loads((root/f"evidence/{name}.json").read_text())

plateau = Profile(((0,4,1),(4,8,0),(8,15,2)))
assert plateau.inverse(4) == {"status":"plateau","from_m":4,"to_m":8}
assert plateau.inverse(20)["status"] == "beyond"
assert plateau.inverse(18)["to_m"] == 15
for n in (2, 3, 6, 7):
    assert bounds(plateau, n, 2, 0.5**n)["effort"] == {"status":"plateau","from_m":4,"to_m":8}
try:
    analyze(plateau, [5])
    raise AssertionError("zero effort accepted")
except ValueError:
    pass
for factor in (1e-8, .4, 2, 1e8):
    p = Profile(((10,50,factor),(50,130,.12*factor)))
    z = bounds(p, 8, 42.5)["effort"]["to_m"]
    assert math.isclose(z,110.516679892425)
for n in (3,8,20):
    uni=Profile(((4,40,1),(40,121,1)))
    for m in (4, 5, 32.5, 40, 60, 121):
        a=bounds(uni,n,m)
        assert a["metres"] == a["effort"]
rows = list(csv.DictReader((root/"evidence/coverage.csv").open()))
assert len(rows) == 24
for r in rows:
    assert int(r["finite"]) + int(r["outside"]) == int(r["repeats"])
    assert int(r["finite_covered"]) + int(r["outside"]) == int(r["covered"])
    if int(r["finite"]):
        assert float(r["finite_conditional_coverage"]) == int(r["finite_covered"]) / int(r["finite"])
    else:
        assert r["finite_conditional_coverage"] == ""
    assert abs(float(r["exact"])-float(r["coverage"])) < .015
    if r["method"] == "effort" and r["scenario"] != "hidden_loss":
        assert abs(float(r["coverage"])-.95)<.01
    if r["scenario"] == "hidden_loss" and r["n"]=="8":
        assert float(r["coverage"]) < .85
    if r["scenario"] == "near_zero" and r["n"]=="8" and r["method"]=="effort":
        assert float(r["outside_fraction"])>.5
with gzip.open(root/"evidence/maxima.csv.gz","rt") as raw:
    assert sum(1 for _ in csv.DictReader(raw)) == 144000
cfg = json.loads((root/"data/scenarios.json").read_text())
for case in json.loads((root/"evidence/counterexamples.json").read_text()):
    s=next(s for s in cfg["scenarios"] if s["name"] == case["scenario"])
    rate=[e*p for e,p in zip(s["effort"],s["preservation"])]
    assert draw(case["seed"],case["n"],40,80,rate) == case["heights_m"]
    assert case["upper"]["effort"]["to_m"] < case["truth_m"]
groups = Counter()
with gzip.open(root/"evidence/cluster-outcomes.csv.gz", "rt") as raw:
    for row in csv.DictReader(raw):
        key = row["independent_events"], row["offset"]
        groups[key, "repeats"] += 1
        for name in ("all_covered", "one_per_event_covered", "all_outside", "one_per_event_outside"):
            groups[key, name] += int(row[name])
clusters = list(csv.DictReader((root/"evidence/clusters.csv").open()))
assert len(clusters) == 16
for row in clusters:
    key = row["independent_events"], row["offset"]
    prefix = "all" if row["method"] == "all_specimens" else "one_per_event"
    assert groups[key, "repeats"] == int(row["repeats"]) == 24000
    assert groups[key, prefix+"_covered"] == int(row["covered"])
    assert groups[key, prefix+"_outside"] == int(row["outside"])
    assert abs(float(row["coverage"]) - float(row["exact"])) < .015
    assert int(row["finite_covered"]) == int(row["covered"]) - int(row["outside"])
    assert float(row["finite_conditional_coverage"]) == int(row["finite_covered"]) / int(row["finite"])
for witness in json.loads((root/"evidence/cluster-witnesses.json").read_text()):
    beds = witness["all_heights_by_event_m"]
    profile = Profile(((0, 120, 1),))
    for heights, field in (([z for group in beds for z in group], "all_upper"),
                           ([group[0] for group in beds], "first_upper")):
        assert analyze(profile, heights)["upper"]["effort"] == witness[field]
    assert witness["all_upper"]["to_m"] < witness["truth_m"]
    upper = witness["first_upper"]["to_m"]
    assert upper is None or upper >= witness["truth_m"]
print("PASS • public tiny-tail CSV regressions • plateau/scale/export • 144000 base replicates • 192000 cluster pairs • 16 cluster cells and witnesses")
