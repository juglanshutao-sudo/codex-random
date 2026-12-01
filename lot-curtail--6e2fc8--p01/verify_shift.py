"""Small independent joint-lot oracle, with every equally likely placement enumerated."""
from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from shift_budget import workload


def first_hit(lot, sample, cutoff, defects):
    for positions in combinations(range(lot), defects):
        for t in range(sample + 1):
            rejected = sum(i < t for i in positions)
            if rejected > cutoff or t-rejected >= sample-cutoff or t == sample:
                yield t
                break


if __name__ == "__main__":
    checked = 0
    for cutoff in range(4):
        for counts in product(range(6), repeat=2):
            times = [list(first_hit(5,3,cutoff,n)) for n in counts]
            totals = Counter(a+b for a,b in product(*times))
            expected = {str(t):str(Fraction(v,sum(totals.values()))) for t,v in totals.items()}
            actual = workload(5,3,cutoff,counts,"both",4)
            assert actual["pmf"] == expected and actual["total_probability"] == "1"
            checked += 1
    print(checked, "exact two-lot distributions agree with exhaustive placement pairs")
