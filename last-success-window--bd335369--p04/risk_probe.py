"""V0: trace two fixed success-stop masks by summing all 4096 paths."""
from fractions import Fraction as F
from itertools import product


def probe(rho):
    n, p = 12, F(3, 10)
    a, b = p * (1 - rho), p + (1 - p) * rho
    masks = {"final": {12}, "split": {10, 12}, "independent": {10, 11, 12}}
    wins = dict.fromkeys(masks, F(0))
    total = F(0)
    for path in product((0, 1), repeat=n):
        mass = p if path[0] else 1 - p
        for first, second in zip(path, path[1:]):
            chance = b if first else a
            mass *= chance if second else 1 - chance
        total += mass
        successes = {t for t, x in enumerate(path, 1) if x}
        for rule, mask in masks.items():
            eligible = successes & mask
            if eligible and min(eligible) == max(successes):
                wins[rule] += mass
    print(f"N={n} p={p} rho={rho} paths={2**n} mass={total}")
    for name, value in wins.items():
        print(f"  {name} = {value} ({float(value):.8f})")
    assert total == 1
    return wins


if __name__ == "__main__":
    persistent = probe(F(3, 5))
    split = probe(F(3, 10))
    assert persistent["final"] - persistent["independent"] >= F(1, 10)
    assert split["split"] > max(split["independent"], split["final"])
