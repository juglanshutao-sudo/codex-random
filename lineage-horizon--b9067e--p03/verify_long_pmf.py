"""Exercise the full public exact-PMF path with default Python integer safeguards."""
from decimal import Decimal
from fractions import Fraction as F
from math import comb
from pathlib import Path
import json
import subprocess
import sys


def read_fraction(digits):
    num, sep, den = digits.partition("/")
    # int(Decimal(text)) reads arbitrarily long exact decimal integer strings.
    return F(int(Decimal(num)), int(Decimal(den)) if sep else 1)


def main():
    spec = "examples/long-fractions.json"
    founders, t = 64, 8
    run = subprocess.run([sys.executable, "-E", "-B", "lineage.py", "distribution", spec,
                          "--founders", str(founders), "--generation", str(t)],
                         check=True, capture_output=True, text=True)
    result = json.loads(run.stdout)
    assert result["generation"] == t and result["founders"] == founders
    for law in json.loads(Path(spec).read_text())["laws"]:
        name = law["name"]
        p = F(law["probabilities"][1])**t
        items = result["distributions"][name]
        exact = {int(k): read_fraction(v) for k,v in items.items()}
        oracle = {k: comb(founders,k) * p**k * (1-p)**(founders-k) for k in range(founders+1)}
        assert exact == oracle and sum(exact.values()) == 1
        den_digits = len(items[str(founders)].split("/")[1])
        print(f"{name}: all {len(exact)} masses equal binomial oracle; sum = 1; "
              f"all-survive denominator digits = {den_digits}")
        assert den_digits == 6145
    overflow = subprocess.run([sys.executable,"-E","-B","lineage.py","distribution",
                               "examples/equal-mean.json","--generation","8"],
                              capture_output=True,text=True)
    assert overflow.returncode == 2 and "full support exceeds 128" in overflow.stderr
    print("Support beyond 128: exit 2; actionable bounds error")
    print("Public distribution command ran with Python -E, using interpreter defaults.")


if __name__ == "__main__":
    main()
