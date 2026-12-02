"""Independent exposure arithmetic probe, Dec 2026; run with Python 3."""
from decimal import Decimal as D, ROUND_HALF_UP

ideal = [8 * D(2) ** (D(i) / 3) for i in range(4)]
rounded = [value.quantize(D('.1'), rounding=ROUND_HALF_UP) for value in ideal]
durations = [rounded[0]] + [b - a for a, b in zip(rounded, rounded[1:])]
print("Third-stop target seconds:", *rounded)
print("Lamp bursts:", *durations)
reconstruction = [sum(durations[:i+1]) for i in range(4)]
print("Replayed seconds:", *reconstruction)
assert reconstruction == rounded
for counts in ([0,1,2,3], [0,3,2,1]):
    totals = [sum(t for t, c in zip((2,2,4,8), counts) if c <= i) for i in range(4)]
    print("Covered from left:", counts, "=>", totals)
    assert totals == ([2,4,8,16] if counts[1] == 1 else [2,10,14,16])
