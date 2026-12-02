"""A calibration independent of the full optimizer: C–Am–Dm–G–C."""
from fractions import Fraction
from math import log2

# Root frequencies relative to initial C, spread freely over octaves.
# C→Am shares C (Am's small third); Am→Dm shares A (Dm's fifth);
# Dm→G shares D (G's fifth); G→C shares G (C's fifth).
steps = [Fraction(5, 6), Fraction(2, 3), Fraction(2, 3), Fraction(2, 3)]
root = Fraction(1)
for factor in steps:
    root *= factor
    while root < 1:
        root *= 2
if root > Fraction(3, 2):
    root /= 2  # Return to the starting octave nearest the initial C.
print(f"returned/initial = {root}, shift = {1200*log2(float(root)):.9f} cents")
assert root == Fraction(80, 81)
