"""V0. Validate the two estimation scales and contamination counting."""
from math import isclose
from statistics import fmean, median
from core import boundary_pairs, estimate, profile, shifted

m, c = estimate([0, 1, 5], 1)
expected = (1.5 ** 4) / (2 * (0.457 + .494 / 2 + .045 / 4))
assert m == 4.25 and isclose(c, expected)
print(f"hand fixture: gamma_M={m:.6f}, gamma_CH={c:.6f}")
scores = []
for r in range(8):
    contaminated = shifted(profile(256, .8, 71302 + r), 128, 1, 15)
    rows = [estimate(contaminated, h) for h in range(1, 13)]
    scores.append(tuple(fmean(abs(v[k] - (1 - .8 ** h)) for h, v in enumerate(rows, 1))
                        for k in (0, 1)))
gain = 1 - median(c for m, c in scores) / median(m for m, c in scores)
counts = [len(boundary_pairs(256, h, 126, 5)) for h in range(1, 13)]
assert counts == [2 * min(h, 5) for h in range(1, 13)]
print("cluster crossing counts:", counts)
print(f"8-profile engineering pilot R={gain:.6f} (full test requires 200 profiles)")
