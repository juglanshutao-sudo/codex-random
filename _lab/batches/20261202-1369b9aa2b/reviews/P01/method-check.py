import csv, json, math, random, statistics
from pathlib import Path
from run import measure, population

rows = list(csv.DictReader(Path("evidence/trials.csv").open()))
report = json.loads(Path("evidence/report.json").read_text())
for case in report["results"]:
    for clock, stats in case["clocks"].items():
        picked = [r for r in rows if r["scenario"] == case["scenario"]
                  and int(r["n"]) == case["n"] and r["clock"] == clock]
        diffs = [(float(r["hat"])-float(r["true_variance"]))**2
                 - (float(r["baseline"])-float(r["true_variance"]))**2 for r in picked]
        delta = statistics.mean(diffs)
        se = statistics.stdev(diffs) / math.sqrt(len(picked))
        assert math.isclose(delta, stats["loss_delta"], abs_tol=1e-13)
        assert all(math.isclose(a,b,abs_tol=1e-13) for a,b in zip(
            (delta-1.96*se,delta+1.96*se),stats["loss_delta_ci95"]))
        if clock == "A" and case["n"] == 96:
            print(case["scenario"], delta, se)
print("replication rows",len(rows),"cells",len(report["results"])*3)
for loads in ([0]*3,[1e6]*3):
    print("common loading",loads,measure(random.Random(47),96,[1e-13,2e-13,3e-13],loads))
print("independent tiny A expectation",population([1e-5,1e6,0],[0,0,0],96)[0]["hat_expectation"])
