"""Check the water-filling solver against exhaustive sixths for up to 3 voters."""
from fractions import Fraction as F
from itertools import combinations_with_replacement
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from price import cap

cases = 0
for n in range(4):
    for balances in combinations_with_replacement(range(5), n):
        for cost in range(1, 14):
            # With integer wallets, a feasible linear piece has slope 1, 2 or 3.
            expected = next((F(k, 6) for k in range(25)
                             if sum(min(b, F(k, 6)) for b in balances) == cost), None)
            assert cap(balances, cost) == expected, (balances, cost)
            cases += 1
print(f"{cases} exact-grid checks passed, including empty support and equality at maximum.")
