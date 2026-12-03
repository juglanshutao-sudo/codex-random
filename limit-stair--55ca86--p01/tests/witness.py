"""Two discrete laws with observationally identical reports and distinct p10."""
from collections import defaultdict
from fractions import Fraction as F
import json


def law(hidden):
    return [(hidden,F(1,5)), (F(3,2),F(3,10)), (F(3),F(1,2))]


def observe(law):
    probabilities = defaultdict(F)
    for limit in (1,2):
        for x, mass in law:
            report = f"L={limit}, "+(f"detect {x}" if x >= limit else f"<{limit}")
            probabilities[report] += mass/2
    return {key: str(value) for key,value in sorted(probabilities.items())}


def quantile(law, p):
    cumulative = 0
    for value, mass in sorted(law):
        cumulative += mass
        if cumulative >= p:
            return value


a, b = law(F(1,10)), law(F(9,10))
assert observe(a) == observe(b) and sum(dict(a).values()) == sum(dict(b).values()) == 1
assert quantile(a,F(1,10)) != quantile(b,F(1,10))
print(json.dumps(dict(law_A=[list(map(str,t)) for t in a],law_B=[list(map(str,t)) for t in b],
                      p10_A=str(quantile(a,F(1,10))),p10_B=str(quantile(b,F(1,10))),
                      identical_joint_reports=observe(a)), indent=2))
