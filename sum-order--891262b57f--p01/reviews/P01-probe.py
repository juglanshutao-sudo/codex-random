"""Run from the P01 directory. Independently check reported dyadic errors."""
import csv
import gzip
from collections import Counter
from fractions import Fraction


def dyadic(s):
    if s == "0":
        return Fraction()
    n, e = s.split("p")
    return Fraction(int(n, 16)) * Fraction(2) ** int(e)


for rule, original in (("floor", "registered"), ("relative", "literal")):
    with gzip.open(f"evidence/{original}/observations.csv.gz", "rt") as f:
        obs = [r for r in csv.DictReader(f) if r["family"] != "positive"]
    hits = [sum(r[k + "_hex"] == r["reference"] for r in obs)
            for k in ("ratio", "mass", "uniform")]
    states, ideal, examples = Counter(), Counter(), {}
    with gzip.open(f"evidence/audit-{rule}/cases.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            m = dyadic(r["merge_error"])
            assert sum(dyadic(r[f"level_{i}_error"]) for i in range(1, 6)) == m
            if r["policy"] != "ratio":
                continue
            key = (r["actual"] == r["reference"], r["exact_merge"] == r["reference"])
            states[key] += 1
            if key[0] != key[1]:
                examples.setdefault(key, tuple(r[k] for k in ("span","seed","family","order","actual","exact_merge","reference")))
            for col in ("ideal_blocks_tree", "ideal_blocks_exact_merge"):
                ideal[col] += r[col] == r["reference"]
            ideal["larger_merge_among_misses"] += not key[0] and abs(m) > abs(dyadic(r["local_error"]))
    print(rule, hits, sorted(states.items()), dict(ideal), examples)
