"""按工单示例独立核对总体分母与漏龄档。"""
import csv
from fractions import Fraction
from collections import Counter, defaultdict
from pathlib import Path

inputs = Path(__file__).parent / "examples" / "spec"
by_bin = defaultdict(Counter)
with (inputs / "ages.csv").open() as handle:
    for row in csv.DictReader(handle):
        by_bin[row["length_bin"]][row["age"]] = int(row["read_count"])
raised = Counter()
unknown = total = 0
with (inputs / "lengths.csv").open() as handle:
    for row in csv.DictReader(handle):
        size = int(row["total"])
        total += size
        counts = by_bin[row["length_bin"]]
        if sum(counts.values()) == 0:
            unknown += size
            continue
        for age, count in counts.items():
            raised[age] += size * Fraction(count, sum(counts.values()))
assert raised == {"1": 35, "2": 75}
assert unknown == 7 and sum(raised.values()) + unknown == total == 117
print("age_1,age_2,assigned,unassigned,total")
print(raised["1"], raised["2"], sum(raised.values()), unknown, total, sep=",")
