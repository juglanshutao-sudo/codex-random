"""Run from a pinned Sum Order project directory, using its archived data."""
import csv
import gzip
import random
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from reduction import base_arrays


def dyadic(raw):
    if raw == "0":
        return Fraction()
    mantissa, power = raw.split("p")
    return int(mantissa, 16) * Fraction(2) ** int(power)


for label, rule in [("floor", "below-floor"), ("relative", "relative-20")]:
    path = Path("evidence") / ("audit-" + label) / "cases.csv.gz"
    with gzip.open(path, "rt") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 7680
    keys, counts = set(), Counter()
    for row in rows:
        case = (row["span"], row["seed"], row["family"], row["order"], row["policy"])
        assert case not in keys
        keys.add(case)
        actual = Fraction(float.fromhex(row["actual"]))
        merge = dyadic(row["merge_error"])
        local = dyadic(row["local_error"])
        assert sum(dyadic(row[f"level_{i}_error"]) for i in range(1, 6)) == merge
        assert float(actual - merge).hex() == row["exact_merge"]
        assert float(actual - merge - local).hex() == row["reference"]
        ref = row["reference"]
        labels = { (True, True): "both_hit", (True, False): "merge_recovered_hit",
                   (False, True): "merge_lost_hit", (False, False): "both_miss" }
        assert row["outcome"] == labels[(row["actual"] == ref, row["exact_merge"] == ref)]
        if row["policy"] == "ratio":
            counts[row["outcome"]] += 1
    for row in random.Random(9217).sample(rows, 12):
        values = base_arrays(int(row["span"]), int(row["seed"]), rule)[row["family"]]
        oracle = sum(map(Fraction, values), Fraction())
        actual = Fraction(float.fromhex(row["actual"]))
        assert actual-oracle == dyadic(row["merge_error"]) + dyadic(row["local_error"])
    print(label, len(keys), dict(counts), "12 full exact-input oracles matched")

with gzip.open("evidence/registered/observations.csv.gz","rt") as handle:
    original = list(csv.DictReader(handle))
assert len(original)==2304
for row in original:
    for name in ("ratio","mass","uniform"):
        selected = [int(i) for i in row[name+"_blocks"].split()]
        assert len(set(selected))==4 and min(selected)>=0 and max(selected)<32
print("all 6912 original budgeted block selections have 4 distinct entries")
