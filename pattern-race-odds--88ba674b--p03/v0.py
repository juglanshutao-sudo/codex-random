"""Fair THH vs HHH: independent finite-path audit, no state transitions."""
from fractions import Fraction
from itertools import product


def enumerate_paths(horizon):
    counts = dict(THH=0, HHH=0, open=0)
    for flips in product("HT", repeat=horizon):
        word = "".join(flips)
        for end in range(3, horizon + 1):
            window = word[end-3:end]
            if window in ("THH", "HHH"):
                counts[window] += 1
                break
        else:
            counts["open"] += 1
    return counts


if __name__ == "__main__":
    n = 18
    c = enumerate_paths(n)
    lower = Fraction(c["THH"], 2**n)
    upper = 1 - Fraction(c["HHH"], 2**n)
    print(f"fair coin, horizon={n}, paths={2**n}, counts={c}")
    print(f"P(THH first) in [{lower}, {upper}] = [{float(lower):.6f}, {float(upper):.6f}]")
    assert lower <= Fraction(7, 8) <= upper and c["open"] > 0
