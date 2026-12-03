"""V0: the four-person falsification fixture, independent of V1."""
from fractions import Fraction

records = [(1, "E"), (1, "E"), (1, "C"), (2, "E")]
s = g = flip = Fraction(1)
for t in sorted(set(x for x, _ in records)):
    y = sum(x >= t for x, _ in records)
    d = records.count((t, "E"))
    c = records.count((t, "C"))
    s *= 1 - Fraction(d, y)
    if c:
        g *= 1 - Fraction(c, y - d)
        flip *= 1 - Fraction(c, y)
    tail = Fraction(sum(x > t for x, _ in records), len(records))
    print(f"t={t} Y={y} d={d} c={c} G={g} flip={flip} S*G={s*g} tail={tail}")
    assert s * g == tail and g <= flip
assert g == Fraction(1, 2) and flip == Fraction(3, 4)
