"""Run from project root; validate stored data and reproduce from fresh commands."""
import csv
import gzip
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

saved = Path("evidence/study")
with gzip.open(saved/"pairs.jsonl.gz", "rt") as stream:
    pairs = list(map(json.loads, stream))
with (saved/"metrics.csv").open() as stream:
    metrics = list(csv.DictReader(stream))
assert len(pairs) == len(metrics) == 256
observed = set()
for pair, metric in zip(pairs, metrics):
    observed.add((pair["seed"], pair["support"], pair["bias"]))
    for field in ("seed","support","bias"):
        assert str(pair[field]) == metric[field]
    for name in ("one", "ipf"):
        table = pair[name+"_table"]
        truth = pair["truth"]
        err = max([abs(sum(row)-target) for row,target in zip(table,pair["rows"])] +
                  [abs(sum(col)-target) for col,target in zip(zip(*table),pair["columns"])])
        tv = sum(abs(x-y) for r,t in zip(table,truth) for x,y in zip(r,t)) / 2
        assert abs(err-pair[name+"_error"]) < 1e-14
        assert abs(tv-pair[name+"_tv"]) < 1e-14
        assert math.isclose(float(metric[name+"_tv"]), pair[name+"_tv"])
        assert all(not x or starting > 0 for r, s in zip(table,pair["initial"])
                   for x, starting in zip(r,s))
assert len(observed) == 256
print("256 unique pairs: both fits, structural zeros, CSV metrics, marginal errors and TV verified")
with tempfile.TemporaryDirectory(dir=".") as destination:
    subprocess.run([sys.executable,"-B","bench.py","study",destination],
                   check=True,stdout=subprocess.DEVNULL)
    for name in ("metrics.csv", "pairs.jsonl.gz", "summary.json"):
        assert (Path(destination)/name).read_bytes() == (saved/name).read_bytes()
        print("byte-identical replay:",name)
for action, source, expect in (("fit","calibration",0),("fit","impossible",3),("witness","",0)):
    cmd = [sys.executable,"-B","bench.py",action]
    if source:
        cmd.append("examples/"+source+".json")
    result = subprocess.run(cmd, capture_output=True)
    assert result.returncode == expect
    output = {"calibration":"demo-fit", "impossible":"demo-cut","":"demo-witness"}[source]
    assert json.loads(result.stdout) == json.loads(Path("evidence",output+".json").read_text())
    print("demo verified:",action,source,"exit",expect)
