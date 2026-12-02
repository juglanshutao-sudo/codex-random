"""Independent small-system oracle. Exhausts 3^6 integer inputs."""
from collections import Counter
from fractions import Fraction
from itertools import product

from algebra import reduce_system


def run():
    counts = Counter()
    for a, b, c, d, u, v in product(range(-1, 2), repeat=6):
        original = [(a, b, u), (c, d, v)]
        constraints = [({n: k for n, k in zip("xy", (h, j)) if k},
                        {"m": k} if k else {}) for h, j, k in original]
        pivots, free, conflict = reduce_system(["x", "y"], constraints)
        determinant = a*d - b*c
        if determinant:
            x = Fraction(u*d - b*v, determinant)
            y = Fraction(a*v - u*c, determinant)
            assert not free and not conflict
            assert pivots["x"].rhs.get("m", 0) == x and pivots["y"].rhs.get("m", 0) == y
            counts["unique"] += 1
        elif (a*v != c*u or b*v != d*u
              or any(h == j == 0 and k != 0 for h, j, k in original)):
            assert conflict
            for i in range(3):
                combined = sum(w * original[k][i] for k, w in conflict.proof.items())
                assert combined == (0 if i < 2 else conflict.rhs["m"])
            counts["inconsistent"] += 1
        else:
            assert free and not conflict
            for sample in (-2, 0, 3):
                values = {n: sample + i for i, n in enumerate(free)}
                for n, row in pivots.items():
                    values[n] = row.rhs.get("m", 0) - sum(row.lhs.get(f, 0)*values[f] for f in free)
                assert all(h*values["x"] + j*values["y"] == k for h, j, k in original)
            assert len(free) == (1 if any((a, b, c, d)) else 2)
            counts["parametric"] += 1
    return dict(counts)


if __name__ == "__main__":
    import json
    print(json.dumps(run(), sort_keys=True, indent=2))
