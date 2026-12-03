"""From a V4 project archive, run after generating cc*.csv/json and replay.json."""
from collections import defaultdict
from decimal import Decimal as D, getcontext
from pathlib import Path
from statistics import mean, stdev
import csv
import json
import math

getcontext().prec = 80
sigma = D("0.00001")
loading = D("1000000")
truth = sigma**2 + loading**2

def exact_losses(line, hat_key, base_key):
    hat, base = D(line[hat_key]),D(line[base_key])
    return (hat-truth)**2-(base-truth)**2

def assert_stats(values,result,mean_key,se_key,ci_key):
    m = mean(values)
    e = stdev(values) / D(len(values)).sqrt()
    l,u = m-D("1.96")*e,m+D("1.96")*e
    for actual,reported in zip((m,e,l,u),(result[mean_key],result[se_key],*result[ci_key])):
        assert math.isclose(float(actual),reported,rel_tol=3e-14)
    return [float(v) for v in (m,e,l,u)]

primary = json.loads(Path("cc.json").read_text())["results"][0]["clocks"]
groups = defaultdict(list)
for row in csv.DictReader(Path("cc.csv").open()):
    d = exact_losses(row,"hat","baseline")
    assert math.isclose(float(d),float(row["paired_loss_delta"]),rel_tol=3e-13)
    groups[row["clock"]].append(d)
calc = 2*loading**2*sigma**2-sigma**4*(1+D(3)/95)
for clock,values in groups.items():
    assert len(values)==400
    stats = assert_stats(values,primary[clock],"loss_delta","loss_delta_se","loss_delta_ci95")
    assert math.isclose(float(calc),primary[clock]["analytic"]["loss_delta"],rel_tol=3e-15)
    print("common-carrier",clock,"analytic",calc,"[mean,se,lower,upper]",stats)

ref = json.loads(Path("cc-ref.json").read_text())["results"][0]
repeats=defaultdict(list)
for row in csv.DictReader(Path("cc-ref.csv").open()):
    for name in ("B","C"):
        d=exact_losses(row,"hat_A","baseline_A"+name)
        assert math.isclose(float(d),float(row["paired_loss_A"+name]),rel_tol=3e-13)
        repeats[float(row["sigma_B"]),name].append(d)
for cell in ref["cells"]:
    values=repeats[cell["sigma_B"],cell["reference"]]
    print("reference",cell["sigma_B"],cell["reference"],
          assert_stats(values,cell,"paired_delta","paired_se","ci95"))
assert ref["bracketed_crossings"] == {"B":[],"C":[]}
bench = json.loads(Path("replay.json").read_text())
for item in bench["results"]:
    if item["n"]==96:
        print("registered or descriptive",item["scenario"],
              item["clocks"]["A"]["loss_delta_ci95"],
              item["clocks"]["A"]["analytic"]["hat_expectation"],
              item["clocks"]["A"]["hat"]["negative_fraction"])
