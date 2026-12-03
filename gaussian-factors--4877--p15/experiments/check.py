"""Independent small-grid factor oracle, fixture checks, tampering and CLI tests."""
import copy
import json
import random
import subprocess
import sys
from collections import Counter
from math import isqrt
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from factor import factor
from verify import verify


def trial_oracle(x, y):
    """Search Gaussian lattice divisors up to sqrt(norm), without factoring the norm."""
    factors = Counter()
    while x*x + y*y > 1:
        cutoff = isqrt(x*x + y*y)
        found = False
        trials = sorted((a*a+b*b, a, b) for a in range(1, isqrt(cutoff)+1)
                        for b in range(isqrt(cutoff-a*a)+1) if 1 < a*a+b*b <= cutoff)
        for n, a, b in trials:
            u, ru = divmod(x*a+y*b, n)
            v, rv = divmod(y*a-x*b, n)
            if not (ru or rv):
                factors[a, b] += 1
                x, y = u, v
                found = True
                break
        if not found:
            # No proper divisor can exist: in a nontrivial product at least
            # one factor has norm at most sqrt(N). Rotate the remaining prime.
            for ux, uy in [(1, 0), (0, 1), (-1, 0), (0, -1)]:
                a, b = x*ux+y*uy, y*ux-x*uy
                if a > 0 and b >= 0:
                    factors[a, b] += 1
                    return (ux, uy), factors
    return (x, y), factors


def signature(doc):
    return tuple(doc['unit']), {tuple(r['prime']): r['exponent'] for r in doc['factors']}


def run(*args, input_data=None):
    return subprocess.run([sys.executable, "-B", *args], cwd=PROJECT, input=input_data,
                          text=True, capture_output=True, check=False)


def expect_invalid(doc):
    try:
        verify(doc)
    except ValueError:
        return
    raise AssertionError("tampered certificate accepted")


def main():
    size = 40
    count = 0
    for a in range(-size, size+1):
        for b in range(-size, size+1):
            if a or b:
                doc = factor(a, b)
                assert verify(doc) == (a, b) and signature(doc) == trial_oracle(a, b)
                count += 1
    print(f"direct Gaussian-divisor oracle: {count} nonzero grid points in [-40,40]^2 agree")
    # GAP3 §14.7: first GAP factor -1-i contributes the separate unit -1.
    assert signature(factor(30, 0)) == ((-1, 0), {(1, 1): 2, (3, 0): 1, (1, 2): 1, (2, 1): 1})
    rng = random.Random(487715)
    for _ in range(80):
        a, b = rng.randint(-1200, 1200), rng.randint(-1200, 1200)
        doc = factor(a, b)
        assert verify(doc) == (a, b) and signature(doc) == trial_oracle(a, b)
    print("GAP3 published factorization of 30 and 80 seeded larger oracle cases agree")
    for a, b in [(1000000, 0), (0, -1000000), (707106, 707106), (999999, 1), (999983, 0)]:
        assert verify(factor(a, b), (a, b)) == (a, b)
    print("boundary or large cases: 5 accepted including norm 10^12 and a large inert prime axis")
    for a, b in [(0, 0), (1000000, 1), (-1000001, 0), ("2i", 1)]:
        result = run("gaussian.py", "factor", str(a), str(b))
        assert result.returncode == 2 and not result.stdout and 'Traceback' not in result.stderr
    print("zero, two out-of-domain values and non-integer CLI input: clean exit 2")
    doc = factor(30, 0)
    def change(path, value):
        changed = copy.deepcopy(doc)
        parent = changed
        for key in path[:-1]:
            parent = parent[key]
        parent[path[-1]] = value
        expect_invalid(changed)
    mutations = [
        (["input"], [-30, 0]), (["norm"], 899), (["norm"], True), (["format"], "bad"),
        (["unit"], [1, 1]), (["unit"], [1, 0]), (["factors",0,"prime"], [1,-1]),
        (["factors",0,"prime"], [2,0]), (["factors",0,"exponent"], 3),
        (["factors",0,"quotients",0], [0,0]), (["factors"], list(reversed(doc["factors"]))),
        (["rational",1,"p"], 9), (["rational",2,"sqrt_minus_one"], 0),
        (["rational",2,"euclid_quotients"], []), (["rational",2,"euclid_quotients"], [[0,0]]),
        (["rational",2,"exponent"], 1), (["rational",0,"extra"], False),
    ]
    for path, value in mutations:
        change(path, value)
    valid = run("gaussian.py", "factor", "111", "78", "--json")
    assert valid.returncode == 0
    for program in [["gaussian.py","verify"], ["verify.py"]]:
        args = [*program, "-", "--expect", "111", "78"]
        assert run(*args, input_data=valid.stdout).returncode == 0
        assert run(*program, "-", "--expect", "111", "-78", input_data=valid.stdout).returncode == 2
        for raw in ['{}', '{"input":1,"input":2}', '['*1500+']'*1500, ' '*65537]:
            res = run(*args, input_data=raw)
            assert res.returncode == 2 and "Traceback" not in res.stderr
    print(f"rejected {len(mutations)} altered certificates; both verifier entries accepted fresh stdin and rejected wrong input binding, bad fields, duplicate keys, nesting and oversized file")
    print("all checks passed")


if __name__ == '__main__':
    main()
