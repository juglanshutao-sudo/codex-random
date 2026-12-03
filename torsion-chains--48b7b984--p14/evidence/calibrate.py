"""Small reproducible calibration of the CLI, certificate replay and face-order sensitivity."""
import argparse
import json
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"evidence"))
from test_v1 import bouquet


def integer_oracle(a):
    """Optional independent Smith computation over ZZ. Include [A|q] to find order."""
    from sympy import Matrix, ZZ
    from sympy.matrices.normalforms import smith_normal_form
    def invariants(matrix):
        return [abs(int(x)) for x in smith_normal_form(matrix, domain=ZZ).diagonal() if x]
    matrix = Matrix(a)
    ds = invariants(matrix)
    aug = invariants(matrix.row_join(Matrix.ones(matrix.rows,1)))
    order = math.prod(ds)//math.prod(aug) if len(ds) == len(aug) else None
    return ds,order


def run_geometry(a, perm, source, proof, oracle):
    m = len(a)
    data = bouquet(a,m,[1]*m)
    data["faces"] = [data["faces"][j] for j in perm]
    source.write_text(json.dumps(data))
    t0 = perf_counter()
    child = subprocess.run([sys.executable,"-B",ROOT/"chains.py","--stats",source], capture_output=True,text=True)
    took = round((perf_counter()-t0)*1000,2)
    attempts = json.loads(child.stderr.splitlines()[-1])["attempts"]
    assert sum(v["reduction_operations"] + v["ordering_reserve"] for v in attempts) <= 8192
    record = dict(elapsed_ms=took, exit=child.returncode, attempts=attempts,
                  steps=sum(len(f["walk"]) for f in data["faces"]))
    if oracle:
        ds,order = oracle
        record["oracle_rank"], record["oracle_max_factor_bits"],record["oracle_order"] = len(ds),max((d.bit_length() for d in ds),default=0),order
    if child.returncode == 2:
        assert not child.stdout and attempts[-1]["outcome"] == "resource_limit"
        record["status"] = "resource_limit"
        return record
    child.check_returncode()
    proof.write_text(child.stdout)
    checked = json.loads(subprocess.check_output([sys.executable,"-B",ROOT/"check.py",source,proof]))
    assert checked["valid"]
    if oracle:
        assert checked["invariants"] == ds and checked["minimal_positive_order"] == order
    record.update(status="verified", certificate_ops=checked["checked_operations"],
                  invariants=checked["invariants"], order=checked["minimal_positive_order"])
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracle",action="store_true",help="also cross-check with optional SymPy")
    parser.add_argument("--sizes",type=int,nargs="+",default=[8,14,18,20,22,28,32])
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        source,proof = Path(temp)/"source.json",Path(temp)/"proof.json"
        for n in args.sizes:
            if not 1 <= n <= 32:
                parser.error("sizes must be within 1..32")
            for family in ("sparse","dense"):
                rng = random.Random(1416)
                mask = random.Random(4881)
                a = [[rng.randint(-3,3) for _ in range(n)] for _ in range(n)]
                if family == "sparse":
                    a = [[x if mask.random() < 0.12 else 0 for x in row] for row in a]
                at = [list(col) for col in zip(*a)]
                oracle = integer_oracle(a) if args.oracle else None
                transpose_oracle = integer_oracle(at) if args.oracle else None
                shuffled = list(range(n))
                random.Random(915).shuffle(shuffled)
                equivalent = []
                for label,matrix,permutation,baseline in [
                    ("original",a,range(n),oracle),("reverse",a,reversed(range(n)),oracle),
                    ("shuffled",a,shuffled,oracle),("transpose",at,range(n),transpose_oracle)
                ]:
                    result = run_geometry(matrix, permutation, source,proof,baseline)
                    if label != "transpose":
                        equivalent.append((result["status"],result.get("invariants"),result.get("order")))
                    print(json.dumps(dict(family=family,n=n,variant=label,**result)),flush=True)
                assert equivalent[1:] == [equivalent[0]]*2


if __name__ == "__main__":
    main()
