"""Run in the reviewed project directory: python3 -B reviews/method-probe.py"""
import csv
import io
import json
import subprocess
import sys


def run(*args):
    return subprocess.check_output([sys.executable, "-B", "relay.py", *args], text=True)


def counts(g, q, p):
    mids = 1 << (p-1)
    s = 1 << (g-q+1)
    nearest = mids * max(0, s//2 - int(q == p+1))
    odd = mids * (s-1) if q == p+1 else 0
    return {"nearest": nearest, "odd": odd}


for g in (12, 14):
    rows = list(csv.DictReader(io.StringIO(run("matrix", "--grid-bits", str(g), "--check"))))
    for row in rows:
        p, q = int(row["p"]), int(row["q"])
        k = counts(g, q, p)[row["mode"]]
        assert k == int(row["count"]), (p, q, row)
    print(g, "analytic count matches", len(rows), "rows")
for q in (12, 13):
    s = json.loads(run("scan", "--grid-bits", "12", "--p", "11", "--q", str(q), "--check"))
    observed = {k: v["count"] for k, v in s["modes"].items()}
    assert observed == counts(12, q, 11)
    print("near source precision", q, observed)
