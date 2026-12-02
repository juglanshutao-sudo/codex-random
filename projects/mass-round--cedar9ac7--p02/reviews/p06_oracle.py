"""Independent finite-ticket oracle. Run from the project root."""
import random
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mass_round import analyze, fast_report
from group_sweep import group_law

rng = random.Random(17147)
zero_rows = 0
largest_variance = F(0)
for trial in range(1200):
    n, d = rng.randrange(1, 12), rng.randrange(1, 40)
    ticks = [rng.randrange(0, 3*d+1) for _ in range(n)]
    ticks[-1] += -sum(ticks) % d
    groups = [rng.randrange(3) for _ in ticks]
    groups[0] = 0
    rows = [(str(i), str(g), F(x,d)) for i,(g,x) in enumerate(zip(groups,ticks))]
    tickets = [i for i,x in enumerate(ticks) for _ in range(x)]
    expected = Counter()
    joint = [F(0)] * (n-1)
    for phase in range(d):
        counts = Counter(tickets[phase::d])
        expected[sum(counts[i] for i,g in enumerate(groups) if g == 0)] += 1
        for i in range(n-1):
            joint[i] += F(counts[i]*counts[i+1],d)
    law = {str(k):str(F(v,d)) for k,v in expected.items()}
    result = analyze(rows,"0")["systematic"]
    assert fast_report(rows, "0")["systematic"] == result
    assert law == result["group_distribution"] == group_law(rows,"0")["group_distribution"]
    assert result["adjacent_covariance"] == [str(v-F(ticks[i]*ticks[i+1],d*d)) for i,v in enumerate(joint)]
    zero_rows += ticks.count(0)
    largest_variance = max(largest_variance,F(result["group_variance"]))
print(f"1200 exact independent laws and joint products matched; {zero_rows} zero rows; max observed variance {largest_variance}")
