"""V0 witness from exact subset enumeration, independent of the production search."""
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path

p = json.loads(Path("examples/design.json").read_text())
q = Fraction(p["fraction"])
for cap in (p["witness_cap"], 12):
    rem = q
    chosen = []
    while rem and len(chosen) < p["witness_terms"]:
        d = (rem.denominator + rem.numerator - 1) // rem.numerator
        if d > cap:
            print(f"D={cap} 贪心下一项 1/{d} 超限，余数 {rem}")
            break
        chosen.append(d)
        rem -= Fraction(1, d)
    print(f"D={cap} 已取 {chosen}，余数 {rem}")
    hits = []
    for k in range(1, p["witness_terms"] + 1):
        checks = list(combinations(range(2, cap+1), k))
        matches = [ds for ds in checks if sum(Fraction(1,d) for d in ds) == q]
        print(f"恰 {k} 项：检查 {len(checks)} 个，命中 {matches}")
        hits += matches
    assert (4,6) in hits and (rem == 0) == (cap == 12)
