"""Independent feasibility checks using board arithmetic and an exact two-action tree."""
from fractions import Fraction as F

doubles = {2 * n for n in range(1, 21)} | {50}
hits = {0, 25, 50} | {m * n for n in range(1, 21) for m in (1, 2, 3)}
reachable = {a + b + c for a in hits for b in hits for c in doubles}
gaps = sorted(set(range(2, 171)) - reachable)
assert gaps == [159, 162, 163, 165, 166, 168, 169]
assert max(reachable) == 170
# At 2 with two darts, D1 has equal chances of hitting D1 or S1 (instant bust).
# An alternative aim can drift to D1 with chance 2/5 or miss the board with 3/5.
direct = F(1,2)
safe_then_direct = F(2,5) + F(3,5) * direct
assert safe_then_direct == F(7,10) and safe_then_direct > direct
print("Exact single-visit top:", max(reachable))
print("Three-dart gaps in [2,170]:", gaps)
print("Two darts, remaining 2: D1 now =", direct, "vs alternative then D1 =", safe_then_direct)
