"""Regression of the independent review's missing human Euclidean descent."""
import subprocess
import sys
from pathlib import Path

project = Path(__file__).resolve().parents[1]


def show(a, b):
    return subprocess.check_output([sys.executable, "-B", "gaussian.py", "factor", str(a), str(b)],
                                   cwd=project, text=True)


original = show(111, 78)
expected = [
    "409 = (2) × (266+i) + (−123−2i)    N(r)=15133 < N(B)=70757",
    "266+i = (−2) × (−123−2i) + (20−3i)    N(r)=409 < N(B)=15133",
    "−123−2i = (−6−i) × (20−3i) + (0)    N(r)=0 < N(B)=409",
    "最后非零余数 20−3i，409 = 20² + 3²",
    "余数 (20−3i) × (i) → 3+20i",
    "共轭 (20+3i) × (1) → 20+3i    整除 111+78i，商 6+3i，重数 1",
]
for item in expected:
    assert item in original, item
conjugate = show(111, -78)
assert "→ 3+20i    整除 111−78i" in conjugate
both = show(30, 0)
assert "→ 2+i    整除 30" in both and "→ 1+2i    整除 30" in both
repeated = show(3, 4)
assert "→ 2+i    整除 3+4i，商 2+i，重数 2" in repeated
print("public text: 409 descent has all three quotients, remainders and both norms")
print("last remainder, normalization units, conjugate choice, multiplicities and conjugated input agree")
