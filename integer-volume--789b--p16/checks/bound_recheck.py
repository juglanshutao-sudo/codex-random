"""Author's V2 recheck of the exact signed interval, under the historical direct mode."""
from itertools import product
from math import isqrt
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_volume import check
from volume import solve

for a,b,c,d in product(range(-3,4),repeat=4):
    rows = [[a,b],[c,d]]
    result = solve(rows, True, factor=False)
    limit = min(isqrt((a*a+b*b)*(c*c+d*d)),isqrt((a*a+c*c)*(b*b+d*d)))
    assert result["hadamard_bound"] == str(limit) and result["determinant"] == str(a*d-b*c)
    assert int(result["modulus"]) > 2*limit
    result["prime_residues"].reverse()
    assert check(rows,result)["verified"]
print("V2 recheck: 2401 second-order direct certificates, exact formula, row/column bounds, reversed residues OK")
