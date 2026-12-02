"""Run from the project after the four commands in the report."""
import csv
import gzip
import json
import sys
from collections import Counter
from fractions import Fraction
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from reduction import base_arrays


def dyadic(text):
    if text == "0":
        return Fraction(0)
    significand, exponent = text.split("p")
    return int(significand, 16) * Fraction(2) ** int(exponent)


@cache
def exact_total(span, seed, rule):
    values = base_arrays(span, seed, rule)["concentrated"]
    return sum(map(Fraction, values), Fraction())


for rule, primary, archived, audit, original in [
    ("below-floor", "rerun", "registered", "rerun-audit-floor", "audit-floor"),
    ("relative-20", "rerun-literal", "literal", "rerun-audit-relative", "audit-relative"),
]:
    for new, reference, names in [
        (primary, archived, ("observations.csv.gz", "summary.json")),
        (audit, original, ("cases.csv.gz", "summary.json")),
    ]:
        for name in names:
            assert (Path(new) / name).read_bytes() == (Path("evidence") / reference / name).read_bytes(), (rule, name)
    checked = 0
    cases = Counter()
    with gzip.open(Path(audit) / "cases.csv.gz", "rt") as stream:
        for r in csv.DictReader(stream):
            t = exact_total(int(r["span"]), int(r["seed"]), rule)
            actual = Fraction(float.fromhex(r["actual"]))
            local = dyadic(r["local_error"])
            merge = dyadic(r["merge_error"])
            assert actual - t == local + merge
            assert sum(dyadic(r[f"level_{i}_error"]) for i in range(1, 6)) == merge
            exact_merge = float(t + local)
            assert exact_merge.hex() == r["exact_merge"]
            hitpair = (float(actual) == float(t), exact_merge == float(t))
            if r["policy"] == "ratio":
                cases[hitpair] += 1
            checked += 1
    s = json.loads((Path(primary) / "summary.json").read_text())
    print(rule, "checked", checked, "ratio (tree hit, exact merge hit)", sorted(cases.items()))
    print(rule, "intervals", s["primary_intervals"])
    assert checked == 7680
