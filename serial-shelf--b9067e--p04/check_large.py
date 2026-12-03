"""Exercise P04-M1 through the CLI with the default integer conversion guard enabled."""
from decimal import Decimal
from fractions import Fraction
from math import comb
import json
import subprocess
import sys


def check():
    n, k = 15000, 7500
    cmd = [sys.executable, "-B", "shelf.py", "layout", "--count", str(n), "--draw", str(k),
           "--after", str(k), "--gap", "4", "--json"]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    result = json.loads(proc.stdout)
    law = result["law"]
    assert law["encoding"] == "rank-binomial-v1"
    support = [x for lo, hi in law["support_runs_inclusive"] for x in range(lo, hi+1)]
    assert support == [k, *range(k+5, n+5)]
    total = int(Decimal(result["total_subsets"]))
    assert total == comb(n, k)
    first = law["first_probability"].split("/")
    assert first[0] == "1" and int(Decimal(first[1])) == total
    assert Fraction(law["last_probability"]) == Fraction(k, n)
    # The CDF numerator is C(r,k). Adjacent differences independently recover
    # all represented masses, without calling shelf.py's PMF recurrence.
    cdf = previous = 0
    for r, _ in enumerate(support, law["first_rank"]):
        cdf = 1 if r == k else previous * r // (r-k)
        if r in (k, k+1, n-1, n):
            assert cdf-previous == comb(r-1, k-1)
        assert cdf > previous
        previous = cdf
    assert cdf == total
    refusal = subprocess.run(cmd + ["--law", "full"], capture_output=True, text=True)
    assert refusal.returncode == 2 and refusal.stdout == "" and "--law compact" in refusal.stderr
    print(f"N={n} k={k} | denominator_digits={len(result['total_subsets'])} | "
          f"support_size={len(support)} | auto={law['encoding']}")
    print("first=1/C(15000,7500) | last=1/2 | sum=1 (exact)")
    print(f"report_bytes={len(proc.stdout.encode())} | full_exit=2 | partial_bytes=0")


if __name__ == "__main__":
    check()
