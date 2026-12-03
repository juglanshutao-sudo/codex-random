"""Make products with known factors; use only public commands from the target."""
from collections import Counter
import json
import math
from pathlib import Path
import random
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

project = Path(sys.argv[1]).resolve()
def run(*argv, cwd=project, data=None):
    return subprocess.run([sys.executable, "-B", *argv], cwd=cwd, input=data, capture_output=True, text=True)
def mul(z, w):
    a, b = z
    c, d = w
    return a*c-b*d, a*d+b*c
def norm(z):
    return sum(v*v for v in z)
def certified(a, b):
    res = run("gaussian.py", "factor", str(a), str(b), "--json")
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)
def int_prime(n):
    return n > 1 and all(n % k for k in range(2, math.isqrt(n)+1))

print("Python", sys.version.split()[0])
# Classify these independently by the norm prime criterion and the 3 mod 4 axis rule.
primes = [(1,1), (1,2), (2,1), (3,0), (2,3), (3,2), (2,5), (5,2), (7,0), (20,3)]
for a, b in primes:
    assert int_prime(a*a+b*b) if b else (int_prime(a) and a%4 == 3)
rng = random.Random(271828)
units = [(1,0),(-1,0),(0,1),(0,-1)]
greatest_norm = 0
for index in range(92):
    unit = units[index % 4]
    z = unit
    counts = Counter()
    for _ in range(index % 15):
        p = rng.choice(primes)
        next_z = mul(z,p)
        if norm(next_z) <= 10**12:
            z = next_z
            counts[p] += 1
    cert = certified(*z)
    actual = {tuple(row["prime"]): row["exponent"] for row in cert["factors"]}
    assert list(actual) == sorted(counts, key=lambda g: (norm(g), g))
    assert actual == counts and tuple(cert["unit"]) == unit and cert["norm"] == norm(z)
    greatest_norm = max(greatest_norm, norm(z))
print("92 known products matched expected units, prime ordering and multiplicities. Largest norm", greatest_norm)
with TemporaryDirectory() as tmp:
    shutil.copyfile(project/"verify.py", Path(tmp)/"verify.py")
    cert = certified(111, 78)
    f = Path(tmp)/"copy.json"
    f.write_text(json.dumps(cert))
    res = run("-S", "verify.py", "copy.json", "--expect", "111", "78", cwd=tmp)
    assert res.returncode == 0
    print("isolated checker reopened fresh certificate:", res.stdout.strip())
    res = run("-S", "verify.py", "copy.json", "--expect", "111", "-78", cwd=tmp)
    assert res.returncode == 2
    print("conjugate expectation, exit", res.returncode, res.stderr.strip())
    w = next(row for row in cert["rational"] if row["p"] == 409)
    a,b = (409,0),(w["sqrt_minus_one"],1)
    for q in w["euclid_quotients"]:
        m = mul(tuple(q),b)
        r = a[0]-m[0],a[1]-m[1]
        print("p=409, A B q r, norms of B and r:", a,b,tuple(q),r,norm(b),norm(r))
        assert norm(r) < norm(b)
        a,b = b,r
    assert b==(0,0) and norm(a)==409
    w["euclid_quotients"] = w["euclid_quotients"][:-1]
    res = run("-S","verify.py","-","--expect","111","78",cwd=tmp,data=json.dumps(cert))
    assert res.returncode == 2
    print("truncated descent, exit", res.returncode, res.stderr.strip())
print("default text for 111 78:")
print(run("gaussian.py", "factor", "111", "78").stdout.rstrip())
for z in ((0,0),(1000000,1),(0,-1),(0,1000000)):
    print("boundary", z, "exit", run("gaussian.py","factor", *map(str,z)).returncode)
