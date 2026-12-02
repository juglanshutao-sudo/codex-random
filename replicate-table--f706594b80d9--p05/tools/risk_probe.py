"""Independent column-by-column audit of the two sample datasets and ratio arithmetic."""
import csv
from fractions import Fraction
import gzip
import json
from math import sqrt
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "examples" / "data"


def totals(records):
    cols = ["PWGTP", *[f"PWGTP{i}" for i in range(1, 81)]]
    return [sum(int(r[k]) for r in records) for k in cols]


def error(values):
    return sqrt(sum((v - values[0])**2 for v in values[1:]) / 20)


def probe():
    with gzip.open(DATA/"dc_person.csv.gz", "rt") as f:
        dc = list(csv.DictReader(f))
    with (DATA/"wy_age85plus_public_person.csv").open() as f:
        wy = list(csv.DictReader(f))
    with (DATA/"official.csv").open() as f:
        published = {(r["STATE"], r["CHARACTERISTIC"]): r for r in csv.DictReader(f)}
    report = {}
    for state, label, domain in [("11","Total population",dc),
                                 ("11","Total males (SEX=1)",[r for r in dc if r["SEX"]=="1"]),
                                 ("11","Age 0-4",[r for r in dc if int(r["AGEP"]) <= 4]),
                                 ("56","Age 85 and over",wy)]:
        vals = totals(domain)
        official = [int(published[state,label][k]) for k in ("PUMS_EST_23","PUMS_SE_23","PUMS_MOE_23")]
        se = error(vals)
        comparison = [vals[0], round(se), round(1.645 * se)]
        assert comparison == official
        report[state+" / "+label] = {"records":len(domain), "point":vals[0], "SE":se, "MOE90":1.645*se,
                                     "published_rounded":official}
    num = [20]+[30]*40+[10]*40
    den = [50]+[50]*40+[60]*40
    exact = [100*Fraction(n,d) for n,d in zip(num,den)]
    fixed = [100*Fraction(n,den[0]) for n in num]
    report["synthetic_percent"] = {"full": float(exact[0]), "recomputed_base_SE": error(exact),
                                   "fixed_base_SE": error(fixed)}
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    probe()
