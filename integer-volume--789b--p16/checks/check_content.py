"""Check content identities and tampering independently of the producer's extraction rule."""
import copy
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check_volume import bareiss, check
from documents import matrix_from
from volume import solve
from workloads import oriented_basis


def rejected(proof):
    try:
        check(rows,proof)
    except ValueError:
        return
    raise AssertionError("altered factorization accepted")


rows, det = oriented_basis()
example = json.loads((ROOT/"evidence/oriented-basis-v3.cert.json").read_text())
direct = json.loads((ROOT/"evidence/oriented-basis.cert.json").read_text())
assert solve(rows) == example and solve(rows, factor=False) == direct
assert check(rows,example)["verified"] and check(rows,direct)["verified"]
assert int(example["determinant"]) == det
assert example["prime_residues"][0] == [1_000_000_007, 0]
assert example["factorization"]["quotient_residues"][0] == 1_000_000_006
assert int(example["modulus"]) <= 2*int(example["hadamard_bound"])
assert int(example["modulus"]) > 2*int(example["factorization"]["quotient_bound"])
for field,value in [("row_divisors", ["2"]*6), ("column_divisors",["0"]*6),
                    ("quotient","1"),("quotient_bound","99"),
                    ("quotient_residues",[0,0])]:
    corrupted = copy.deepcopy(example)
    corrupted["factorization"][field]=value
    rejected(corrupted)
bad = copy.deepcopy(example)
bad["prime_residues"][0][1] = 1
rejected(bad)
for rows in ([[6,-30],[14,-105]], [[0,-10],[14,-21]], [[6,12],[12,24]], [[0,6],[0,12]],
             [[7]], [[-32]], [[0]], [], [[3,6,2],[14,7,21],[11,-11,33]]):
    for small in (False,True):
        a, b = solve(rows,small), solve(rows,small,factor=False)
        assert a["determinant"] == b["determinant"] == str(bareiss(rows))
        assert all(check(rows,c)["verified"] for c in (a,b))
print("content certificate reopened; p divides extracted factor; 6 mutations rejected; 18 direct/factored cases agree")
