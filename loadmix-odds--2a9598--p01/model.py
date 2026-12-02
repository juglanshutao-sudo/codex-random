"""Exact population and fixed-design sampling laws for two load classes."""
from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import accumulate
from math import comb, lcm, log
from random import Random


def odds(p):
    return p / (1 - p)


def move(p, ratio):
    return ratio * p / (1 + (ratio - 1) * p)


def mix(light, heavy, share):
    return light + share * (heavy - light)


@dataclass(frozen=True)
class Case:
    light: F
    heavy: F
    odds_ratio: F
    old_mix: F
    new_mix: F
    target_mix: F

    @classmethod
    def read(cls, data):
        if not isinstance(data, dict) or set(data) != set(cls.__annotations__):
            raise ValueError("case must contain exactly " + ", ".join(cls.__annotations__))
        if any(type(v) not in (str, int) for v in data.values()):
            raise ValueError("use integer values or quoted exact decimals / fractions")
        c = cls(**{name: F(v) for name, v in data.items()})
        if not (0 < c.light < 1 and 0 < c.heavy < 1 and c.odds_ratio > 0):
            raise ValueError("both baseline risks must be strictly between 0 and 1; odds_ratio > 0")
        if any(not 0 <= x <= 1 for x in (c.old_mix, c.new_mix, c.target_mix)):
            raise ValueError("load shares must be in [0, 1]")
        return c

    def risks(self):
        return ((self.light, self.heavy),
                (move(self.light, self.odds_ratio), move(self.heavy, self.odds_ratio)))


def analyze(c):
    old, new = c.risks()
    r0, r1 = mix(*old, c.old_mix), mix(*new, c.new_mix)
    s0, s1 = mix(*old, c.target_mix), mix(*new, c.target_mix)
    crude, standardized = odds(r1) / odds(r0), odds(s1) / odds(s0)
    at_zero, slope = new[0] - r0, new[1] - new[0]
    at_one = at_zero + slope
    root = -at_zero / slope if slope else None
    if slope == 0:
        region = "all_tied" if at_zero == 0 else "never_tied"
    elif 0 <= root <= 1:
        region = "endpoint" if root in (0, 1) else "interior"
    else:
        region = "outside"
    factors = (c.odds_ratio, standardized / c.odds_ratio, crude / standardized)
    return {
        "risks": {"old_by_load": old, "new_by_load": new, "crude": (r0, r1),
                  "standardized": (s0, s1)},
        "odds_ratios": {"conditional": c.odds_ratio, "standardized": standardized, "crude": crude},
        "crude_decomposition": dict(zip(("conditional", "noncollapsibility", "composition"), factors)),
        "log_terms": [log(v.numerator) - log(v.denominator) for v in factors],
        "boundary": {"risk_difference_at_new_mix_zero": at_zero, "slope": slope,
                     "risk_difference_at_new_mix_one": at_one, "root": root, "region": region},
    }


def design(c, n):
    if not 1 <= n <= 256:
        raise ValueError("finite experiment needs 1..256 units in each version")
    counts = [share * n for share in (c.old_mix, c.new_mix)]
    if any(k.denominator != 1 for k in counts):
        raise ValueError("each version's heavy share times n must be integral; change n or shares")
    return [(n - int(k), int(k)) for k in counts]


def scoring(c, counts, standardize):
    if not standardize:
        return [[1, 1], [1, 1]]  # same total sample size in each version
    target = [1 - c.target_mix, c.target_mix]
    if any(w and not n for arm in counts for w, n in zip(target, arm)):
        return None
    weights = [[w / n if n else F(0) for w, n in zip(target, arm)] for arm in counts]
    scale = lcm(*(w.denominator for arm in weights for w in arm))
    return [[int(scale * w) for w in arm] for arm in weights]


def binomial_masses(n, p):
    """Unnormalized integer masses; their sum is p.denominator ** n."""
    a, b = p.numerator, p.denominator - p.numerator
    return [comb(n, k) * a ** k * b ** (n - k) for k in range(n + 1)]


def score_law(masses, weights):
    result = defaultdict(int)
    for k, left in enumerate(masses[0]):
        for j, right in enumerate(masses[1]):
            result[k * weights[0] + j * weights[1]] += left * right
    return result


def compare_laws(old, new):
    keys = sorted(old)
    cumulative = [0] + list(accumulate(old[k] for k in keys))
    total = cumulative[-1] * sum(new.values())
    higher = tied = 0
    for k, mass in new.items():
        higher += mass * cumulative[bisect_left(keys, k)]
        tied += mass * old.get(k, 0)
    return {"lower": F(total - higher - tied, total), "tie": F(tied, total), "higher": F(higher, total)}


def exact_experiment(c, n):
    counts = design(c, n)
    masses = [[binomial_masses(k, p) for k, p in zip(arm, risks)]
              for arm, risks in zip(counts, c.risks())]
    outcomes = {}
    for label in ("crude", "standardized"):
        weights = scoring(c, counts, label == "standardized")
        if weights is None:
            outcomes[label] = None
        else:
            laws = [score_law(arm, w) for arm, w in zip(masses, weights)]
            outcomes[label] = compare_laws(*laws)
    return {"counts_old_new_light_heavy": counts, "probabilities": outcomes}


def simulate(c, n, runs, seed):
    """Independent random draws. Fraction arithmetic ranks standardized observed risks."""
    rng = Random(seed)
    counts = design(c, n)
    risk = [[float(p) for p in arm] for arm in c.risks()]
    target = (1 - c.target_mix, c.target_mix)
    supported = all(not w or k for arm in counts for w, k in zip(target, arm))
    bins = {"crude": [0, 0, 0], "standardized": [0, 0, 0] if supported else None}
    for _ in range(runs):
        cells = [[sum(rng.random() < p for _ in range(k)) for k, p in zip(arm, row)]
                 for arm, row in zip(counts, risk)]
        diff = sum(cells[1]) - sum(cells[0])
        bins["crude"][1 + (diff > 0) - (diff < 0)] += 1
        if supported:
            totals = [sum(w * F(x, k) for w, x, k in zip(target, arm, sizes) if w)
                      for arm, sizes in zip(cells, counts)]
            d = totals[1] - totals[0]
            bins["standardized"][1 + (d > 0) - (d < 0)] += 1
    return bins
