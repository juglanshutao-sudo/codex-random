"""Independent direction-sequence oracle and cross-checks. Optional: --scipy."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import product
from math import isclose
import subprocess
import sys
from mcnemar import null_rows, rates, witnesses

def check_sequences():
    total = 0
    for d in range(11):
        counts = [sum(s) for s in product((0,1), repeat=d)]
        total += len(counts)
        hist = Counter(counts)
        expected = []
        for b in range(d+1):
            left = sum(x <= b for x in counts)
            right = sum(x >= b for x in counts)
            p = min(F(1), F(2*min(left,right), len(counts)))
            m = F(2*min(left,right) - hist[b], len(counts))
            expected.append((p,m))
        assert tuple(expected) == null_rows(d)
        for alpha in map(F, (".01",".05",".1","1/32")):
            for q in map(F, ("0",".2",".35",".5",".65",".8","1")):
                sim = rates(d, alpha, q)
                for j, key in enumerate(("exact","mid")):
                    prob = sum(q**b * (1-q)**(d-b) for b in counts if expected[b][j] <= alpha)
                    assert F(sim[key]["fraction"]) == prob
    return total


def check_minima():
    # Independent partitions of n into four cells, both signs and equal margins.
    switches = {}
    for n in range(1,9):
        groups = defaultdict(lambda:[set(),set()])
        for a in range(n+1):
            for b in range(n-a+1):
                for c in range(n-a-b+1):
                    e = n-a-b-c
                    for i,p in enumerate(null_rows(b+c)[b]):
                        groups[c+e,b+e][i].add(p <= F(1,20))
        for pair in groups.values():
            for i,states in enumerate(pair):
                if len(states)==2:
                    switches.setdefault(("exact","mid")[i], n)
    result = witnesses(8, F(1,20))["witnesses"]
    assert switches == {k:r["minimum_n"] for k,r in result.items()} == {"mid":7,"exact":8}
    return switches


def check_grid():
    for d in range(61):
        for alpha in map(F, (".01",".05",".10")):
            for q in map(F, (".2",".35",".5")):
                row = rates(d,alpha,q)
                mirror = rates(d,alpha,1-q)
                for key in ("mid","exact"):
                    assert row[key] == mirror[key]
                assert F(row["mid"]["fraction"]) >= F(row["exact"]["fraction"])
                if q == F(1,2):
                    assert F(row["exact"]["fraction"]) <= alpha


def check_cli():
    for args in [["table","-1","0","0","0"], ["table","0","0","0","0"],
                 ["sweep","--d-min","3","--d-max","2"],["sweep","--q","nan"],
                 ["margins","5","6","1"], ["witness","--alpha","1"]]:
        result = subprocess.run([sys.executable, "mcnemar.py", *args], capture_output=True)
        assert result.returncode == 2 and not result.stdout and b"error:" in result.stderr
    assert null_rows(0) == ((1,1),)
    assert null_rows(5)[5] == (F(1,16),F(1,32))
    assert null_rows(8)[7] == (F(9,128),F(5,128))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scipy", action="store_true")
    args = parser.parse_args()
    print("independent direction sequences:", check_sequences())
    print("independent fixed-margin minima:", check_minima())
    check_grid()
    check_cli()
    print("grid symmetry, null size, dominance, edge cases and 6 invalid CLI inputs: PASS")
    if args.scipy:
        import scipy
        from scipy.stats import binomtest
        cases = 0
        for d in range(1,61):
            for b in range(d+1):
                oracle = binomtest(b,d,0.5).pvalue
                assert isclose(oracle,float(null_rows(d)[b][0]),rel_tol=5e-13,abs_tol=1e-15)
                cases += 1
        print("SciPy",scipy.__version__,"equal-null two-sided comparisons:",cases)
