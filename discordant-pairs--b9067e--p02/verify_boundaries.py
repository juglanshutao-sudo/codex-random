"""Independent checks of CLI output at inclusive thresholds and high precision."""
from decimal import Decimal
from fractions import Fraction as F
import json
from math import comb
import subprocess
import sys


def query(*args):
    result = subprocess.run([sys.executable, "mcnemar.py", *args], text=True,
                            capture_output=True, check=True)
    assert not result.stderr
    return [json.loads(x) for x in result.stdout.splitlines()]


def exact_text_as_fraction(text):
    numerator, _, denominator = text.partition("/")
    return F(int(Decimal(numerator)), int(Decimal(denominator or "1")))


def oracle(d, q, alpha):
    masses = [comb(d,b) for b in range(d+1)]
    accepted = {"exact": [], "mid": []}
    totals = {"exact": F(0), "mid": F(0)}
    for b, mass in enumerate(masses):
        equal = sum(w for w in masses if w == mass)
        stricter = sum(w for w in masses if w < mass)
        exact = F(stricter+equal, 2**d)
        mid = F(1) if 2*b==d else F(2*stricter+equal, 2**(d+1))
        for key,p in (("exact",exact), ("mid",mid)):
            if p > alpha:
                accepted[key].append(b)
            else:
                totals[key] += mass*q**b*(1-q)**(d-b)
    intervals = {k: [v[0], v[-1]] if v else [] for k,v in accepted.items()}
    return intervals, totals


def verify(row):
    q, a = F(row["q"]), F(row["alpha"])
    intervals, totals = oracle(row["d"],q,a)
    for method in ("exact","mid"):
        assert row[method]["accept_b"] == intervals[method]
        assert exact_text_as_fraction(row[method]["fraction"]) == totals[method]
        assert row[method]["rate"] == float(totals[method])


if __name__ == "__main__":
    for a in (".499999", ".5", ".500001", ".99"):
        result = query("sweep","--d-min","0","--d-max","3","--q","0",".5","1","--alpha",a)
        assert len(result) == 12
        for row in result:
            verify(row)
        print("alpha", a, "12 complete rows; d=1,q=.5 mid:", result[4]["mid"])
    qs = [".5",".12345678901234567",".1234567890123456789"]
    rows = query("sweep","--d-min","255","--d-max","256","--q", *qs)
    assert len(rows) == 6
    for row in rows:
        verify(row)
    print("mixed long-rational sweep: 6 complete rows, 12 exact comparisons")
    for row in rows[-2:]:
        print("d=256 q",row["q"],"mid numerator/denominator digit lengths",
              [len(s) for s in row["mid"]["fraction"].split("/")])
