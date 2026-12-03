"""Check the inverse norm problem against independently enumerated lattice points."""
import json
import subprocess
import sys
from collections import defaultdict
from math import isqrt
from pathlib import Path

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project))
from squares import representations


def orbit_size(x, y):
    return len({(a*s, b*t) for a,b in [(x,y),(y,x)] for s in (-1,1) for t in (-1,1)})


def check(n, pairs):
    row = representations(n)
    assert row["pairs"] == sorted([list(z) for z in pairs]), n
    assert row["signed_count"] == sum(orbit_size(*z) for z in pairs), n
    if row["obstruction"] is None:
        assert pairs
    else:
        p = row["obstruction"]
        assert not pairs and p % 4 == 3
        rest = n
        exponent = 0
        while rest % p == 0:
            rest //= p
            exponent += 1
        assert exponent % 2 == 1 and all(p % d for d in range(2, isqrt(p)+1))


def cli(n, as_json=False):
    args = [sys.executable, "-B", "gaussian.py", "squares", str(n)]
    if as_json:
        args.append("--json")
    return subprocess.run(args, cwd=project, text=True, capture_output=True)


def main():
    limit = 10000
    table = defaultdict(list)
    for x in range(isqrt(limit//2)+1):
        for y in range(x, isqrt(limit-x*x)+1):
            table[x*x+y*y].append((x, y))
    for n in range(limit+1):
        check(n, table[n])
    print("inverse norm: 10001 consecutive norms 0..10000 match direct lattice scan, including signed orbit counts and all no-solution obstructions")
    large = [10**12, 10**12-1, 999983**2, 5**8*13**3, 5*13*17*29*37*41,
             2*5*13*17*29*37*41, 999999**2+1]
    for n in large:
        pairs = []
        for x in range(isqrt(n//2)+1):
            y = isqrt(n-x*x)
            if x*x+y*y == n:
                pairs.append((x, y))
        check(n, pairs)
    print(f"{len(large)} additional norms through 10^12 checked by direct integer-square search")
    for n in [0, 1, 3, 25, 50, 65, 325, 10**12]:
        proc = cli(n, True)
        assert proc.returncode == 0 and json.loads(proc.stdout) == representations(n)
    assert "3 ≡ 3 (mod 4)" in cli(3).stdout
    assert "算入顺序与正负号共 24 个格点" in cli(325).stdout
    for n in [-1, 10**12+1, "3/2"]:
        res = cli(n)
        assert res.returncode == 2 and not res.stdout and "Traceback" not in res.stderr
    print("squares CLI: eight JSON cases, two text cases, three invalid inputs passed")


if __name__ == '__main__':
    main()
