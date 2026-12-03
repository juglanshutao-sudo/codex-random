"""Run from the frozen project directory."""
import csv
from collections import defaultdict
import gzip
from math import isclose, sqrt
from pathlib import Path
import subprocess
import sys
import tempfile


with tempfile.TemporaryDirectory() as work:
    root = Path(work) / "grid"
    subprocess.run([sys.executable, "-B", "echo.py", "grid", "--out", str(root)], check=True,
                   stdout=subprocess.DEVNULL)
    waves = defaultdict(lambda: defaultdict(dict))
    with gzip.open(root/"raw.csv.gz", "rt") as source:
        for row in csv.DictReader(source):
            waves[row["case"]][int(row["year"])][int(row["age"])] = int(row["observed_count"])
    counts = defaultdict(lambda: [0, 0, 0])
    for case in csv.DictReader((root/"cases.csv").open()):
        observed = waves[case["case"]]
        y, z = sorted(observed)
        def residuals(year):
            n = observed[year]
            return {a: 5*n[a]/sum(n[j] for j in range(a-2,a+3))-1 for a in range(23,63)
                    if sum(n[j] for j in range(a-2,a+3))}
        first, second = residuals(y), residuals(z)
        cells = [a for a in first if a in second and a+z-y in second]
        for key, delta in (("age_distance",0),("birth_distance",z-y)):
            value = sqrt(sum((first[a]-second[a+delta])**2 for a in cells)/len(cells))
            assert isclose(value,float(case[key]),abs_tol=2e-14), (case["case"],key)
        called = case["residual"] != "ambiguous"
        classified = counts["unique" if case["truth"] else "mixed"]
        classified[0] += 1
        classified[1] += called
        classified[2] += bool(case["truth"]) and called and case["residual"] != case["truth"]
    rows = list(csv.DictReader((root/"rates.csv").open()))
    for scope, (n,k,bad) in counts.items():
        row = next(r for r in rows if (r["truth_scope"],r["method"],r["dimension"])
                   == (scope,"residual","all"))
        assert isclose(float(row["coverage"]),k/n)
        assert (isclose(float(row["error_given_classified"]),bad/k) if scope=="unique"
                else row["error_given_classified"]=="")
        print(scope,"N",n,"classified",k,"errors",bad if scope=="unique" else None,"coverage",k/n)
    print("recomputed two distances per case",len(waves),"ages",
          sum(len(c) for w in waves.values() for c in w.values()))
