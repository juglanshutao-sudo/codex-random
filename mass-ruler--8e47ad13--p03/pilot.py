"""Small independent V0 probe using sorted samples for W1."""
import numpy as np

rng = np.random.default_rng(443)
n = 16
for distance in (8, 16, 32):
    # Denominator 64 gives an exact four-bin uniform and 1/16 mixture.
    p = np.repeat(np.arange(4), 16)
    shifted = p + 1
    mixed = np.r_[np.repeat(np.arange(4), 15), np.arange(4) + distance]
    scores = [float(np.abs(np.sort(p) - np.sort(x)).mean()) for x in (shifted, mixed)]
    print(f"D={distance} exact W1(S,C)={scores}")
    assert scores == [1.0, distance / 16]
misses = int((rng.binomial(n, 1/16, 512) == 0).sum())
print(f"pilot n=16, e=1/16: zero remote hits {misses}/512, exact {(15/16)**16:.6f}")
