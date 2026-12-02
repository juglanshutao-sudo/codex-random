"""V0: exhaust every 5-bit path and compare two transient-state recursions."""
from fractions import Fraction as F
from itertools import product
from math import prod


def crossing(bits, family, threshold):
    increments = [2 if bit else -1 for bit in bits]
    for end in range(1, len(bits) + 1):
        if family == "run":
            hit = end >= threshold and all(bits[end - threshold:end])
        else:
            hit = max(sum(increments[k:end]) for k in range(end)) >= threshold
        if hit:
            return end
    return 0


def path_oracle(ps, family, threshold):
    mass = [F(0)] * (1 + len(ps))
    for bits in product((0, 1), repeat=len(ps)):
        mass[crossing(bits, family, threshold)] += prod(
            p if bit else 1 - p for bit, p in zip(bits, ps))
    return mass


def prototype(ps, family, threshold):
    live = {0: F(1)}
    alarms = []
    for p in ps:
        following = {}
        event = F(0)
        for s, q in live.items():
            for target, weight in ((s + (2 if family == "cusum" else 1), p),
                                   (max(0, s - 1) if family == "cusum" else 0, 1 - p)):
                if target >= threshold:
                    event += q * weight
                else:
                    following[target] = following.get(target, 0) + q * weight
        live = following
        alarms.append(event)
    return [sum(live.values()), *alarms]


if __name__ == "__main__":
    schedule = [F(1, 4), F(1, 4), F(3, 4), F(3, 4), F(1, 4)]
    for family, threshold in (("cusum", 4), ("run", 2)):
        expected = path_oracle(schedule, family, threshold)
        actual = prototype(schedule, family, threshold)
        assert expected == actual and sum(actual) == 1
        print(f"{family} threshold={threshold} paths=32 [no_alarm, t1..t5]:",
              ", ".join(map(str, actual)), "exact match")
