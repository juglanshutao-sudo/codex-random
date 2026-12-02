"""Compare V3 Laplace order probabilities to direct one-dimensional Bayesian integration."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import contrast


def posterior_mass(start, stop, wins, losses, subdivisions):
    # The Gaussian difference of two independent unit normals has variance two.
    # Integrate with composite Simpson's rule from either side of zero.
    dx = (stop - start) / subdivisions
    total = 0.0
    for k in range(subdivisions + 1):
        d = start + k * dx
        log_density = -d*d/4 - wins*math.log1p(math.exp(-d)) - losses*math.log1p(math.exp(d))
        weight = 1 if k in (0, subdivisions) else (4 if k % 2 else 2)
        total += weight * math.exp(log_density)
    return total * dx / 3


def reference(wins, losses, divisions):
    plus = posterior_mass(0, 18, wins, losses, divisions)
    minus = posterior_mass(-18, 0, wins, losses, divisions)
    return plus/(plus + minus)


print("wins losses   Laplace P(A higher)   integrated P(A higher)   absolute difference")
items = [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}]
for wins, losses in ((1, 0), (3, 1), (4, 4), (12, 3), (20, 0)):
    pairs = [("a", "b")] * wins + [("b", "a")] * losses
    votes = [dict(id=i, winner=w, loser=l, note="") for i, (w,l) in enumerate(pairs, 1)]
    actual = contrast(items, votes, "a", "b")["p_higher"]
    exact = reference(wins, losses, 8000)
    assert abs(exact - reference(wins, losses, 4000)) < 1e-10
    print(f"{wins:>4} {losses:>6} {actual:>21.6f} {exact:>24.6f} {abs(actual-exact):>21.6f}")
