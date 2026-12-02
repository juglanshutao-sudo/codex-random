"""Post-registration validation of the 2023 weighted-game example (eqs. 14, 21)."""
from fractions import Fraction
from itertools import combinations
from math import factorial
from power import QuotaProfile

WEIGHTS = (1, 2, 3, 2, 1, 5, 3, 2, 1, 2, 4, 5, 6, 7, 9, 3, 2, 1, 1, 2)


def enumerate_one(weights, voter, q):
    """Enumerate labelled subsets directly, without cardinality/weight DP."""
    others = list(weights)
    own = others.pop(voter)
    remaining = sum(others)
    marginal = joint = 0
    for k in range(len(weights)):
        mass = factorial(k) * factorial(len(others) - k)
        for group in combinations(others, k):
            s = sum(group)
            if s < q <= s + own:
                marginal += mass
                if remaining - s < q <= remaining - s + own:
                    joint += mass
    orders = factorial(len(weights))
    return Fraction(marginal, orders), Fraction(joint, orders)


def main():
    profile = QuotaProfile(WEIGHTS)
    q = sum(WEIGHTS) // 2
    truth = profile.at(q)
    print(f"20 voters, total={sum(WEIGHTS)}, quota={q}")
    for w in sorted(set(WEIGHTS)):
        i = WEIGHTS.index(w)
        p, d = enumerate_one(WEIGHTS, i, q)
        assert all((truth.power[j], truth.both[j]) == (p, d)
                   for j, t in enumerate(WEIGHTS) if t == w)
        print(f"weight={w}, power={p}, both={d}, direct-subset check passed")
    for quota in range(1, sum(WEIGHTS) + 1):
        a = profile.at(quota)
        assert a == profile.at(sum(WEIGHTS) + 1 - quota)
        assert sum(a.power) == 1
        assert all(0 <= d <= p <= 1 for p, d in zip(a.power, a.both))
    print("All 62 quota dualities, normalization and overlap bounds passed.")
    iid, paired = truth.risks(128)
    print(f"half-quota exact risk ratio = {paired/iid} = {float(paired/iid):.9f}")


if __name__ == "__main__":
    main()
