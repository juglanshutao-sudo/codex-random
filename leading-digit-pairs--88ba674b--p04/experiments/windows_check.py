"""Validate the added word queries against the pair oracle and exact finite powers."""
from itertools import product
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pairs import predictions
from windows import window

for a in (1, 2, 3, 10, 21, 999, 10**18-1):
    expected, _ = predictions(a)
    for index, digits in enumerate(product("123456789", repeat=2)):
        result = window(a, "".join(digits))
        assert result["possible"] == (expected[index] > 0)
        assert math.isclose(result["probability"], expected[index], rel_tol=2e-15)
for a in (2, 3, 13, 999):
    digits = "".join(str(a**n)[0] for n in range(360))
    outcomes = {"".join(w): window(a, "".join(w)) for w in product("123456789", repeat=3)}
    assert math.isclose(math.fsum(v["probability"] for v in outcomes.values()), 1, abs_tol=2e-15)
    assert all(outcomes[digits[i:i+3]]["possible"] for i in range(len(digits)-2))
print("567 pair probabilities, 4 full triple distributions, 1432 exact-integer sample windows verified")
