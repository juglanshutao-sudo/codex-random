import csv, gzip, json, math, statistics
from pathlib import Path
from rank_measure import simulate

for f in sorted(Path("evidence/v1").glob("*/summary.json")):
    summary = json.loads(f.read_text())
    with gzip.open(f.with_name("estimates.csv.gz"),"rt") as stream:
        raw = list(csv.DictReader(stream))
    mu = summary["truth_mean"]
    errs = {k: [(float(r[k])-mu)**2 for r in raw] for k in ("rss","srs_equal","srs_budget")}
    for col, compared in (("equal_measure","srs_equal"),("equal_budget","srs_budget")):
        a,b=map(statistics.mean,(errs["rss"],errs[compared]))
        est, saved=a/b, summary["ratios"][col]
        se=statistics.stdev(x/a-y/b for x,y in zip(errs["rss"],errs[compared]))/math.sqrt(len(raw))
        assert math.isclose(est,saved["estimate"]) and math.isclose(se,saved["log_se"])
    print(f.parent.name,len(raw),est)
cfg=json.loads(Path("examples/uniform.json").read_text())
for offset in (0,2**54):
    p=dict(cfg,population={"kind":"discrete","values":[offset,offset+4]})
    s,_=simulate(p)
    print("offset",offset,"truth variance",s["truth_variance"],"RSS MSE",s["methods"]["rss"]["mse"],
          "equal-budget ratio",s["ratios"]["equal_budget"]["estimate"])
