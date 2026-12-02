"""Compare closed-form candidates against an independent forward register."""
import json
from itertools import product
from gauge import constrain, local


def forward_choices(start, end, modulus, bound):
    position = start
    values = []
    for ticks in range(bound + 1):
        if position == end:
            values.append(ticks)
        position += 1
        if position == modulus:
            position = 0
    return values


def expand(choice, modulus):
    return [] if choice is None else list(range(choice[0], choice[1] + 1, modulus))


def verify():
    n_local = 0
    for m in range(2, 13):
        for a, b in product(range(m), repeat=2):
            for cap in range(3 * m + 1):
                actual = expand(local(a, b, m, cap), m)
                expected = forward_choices(a, b, m, cap)
                if actual != expected:
                    raise AssertionError((m, a, b, cap, actual, expected))
                n_local += 1
    n_joint = 0
    for m in range(3, 6):
        for ends in product(range(m), repeat=3):
            pairs = list(zip((0,) + ends[:-1], ends))
            for cap in range(2 * m + 1):
                direct = [forward_choices(a, b, m, cap) for a, b in pairs]
                candidates = [local(a, b, m, cap) for a, b in pairs]
                oracle = {}
                for path in product(*direct):
                    marginals = oracle.setdefault(sum(path), [set(), set(), set()])
                    for group, value in zip(marginals, path):
                        group.add(value)
                for total in range(3 * cap + 2):
                    expected = oracle.get(total, [set(), set(), set()])
                    got = constrain(candidates, m, total)
                    actual = [set(expand(v, m)) for v in got]
                    if actual != expected:
                        raise AssertionError((m, pairs, cap, total, actual, expected))
                    n_joint += 1
    return {"local_cases": n_local, "joint_cases": n_joint, "mismatches": 0}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
