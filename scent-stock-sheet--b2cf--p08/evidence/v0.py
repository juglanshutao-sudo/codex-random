"""Frozen arithmetic spike. Run from the project directory."""
import csv
from fractions import Fraction as Q
from pathlib import Path

with Path("examples/perfumate.csv").open() as source:
    rows = list(csv.DictReader(line for line in source if not line.startswith("#")))
grams = [Q(row["Weight (g)"]) for row in rows]
net = [w * Q(row["Dilution (%)"]) / 100 for w, row in zip(grams, rows)]
assert sum(grams) == 10 and sum(net) == Q("8.65")
for pct, expected in [(20, Q(".5")), (5, Q("-1"))]:
    needed = [n * 100 / (pct if r["Material"] == "Ambroxan" else Q(r["Dilution (%)"]))
              for n, r in zip(net, rows)]
    headroom = 10 - sum(needed)
    assert headroom == expected
    print(f"Ambroxan {pct}% | required {float(sum(needed)):.2f} g | balance {float(headroom):+.2f} g")
