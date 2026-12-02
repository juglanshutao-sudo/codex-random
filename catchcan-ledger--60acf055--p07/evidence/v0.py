"""Run from project root: python -B evidence/v0.py"""
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import low_group

depths = [0, 2, 2, 4, 7]
mean, weight = low_group(depths, 4)
assert [weight[d] for d in depths] == [1, Fraction(1, 8), Fraction(1, 8), 0, 0]
assert sum(weight[d] for d in depths) == Fraction(5, 4)
assert mean == Fraction(2, 5)
assert low_group(list(reversed(depths)), 4) == (mean, weight)
print(f"depths (mm): {depths}")
print("per-can weights:", ", ".join(str(weight[d]) for d in depths))
print(f"low-quarter mass = {sum(weight[d] for d in depths)}, mean = {mean} mm")
