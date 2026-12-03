"""Narrow experiment on the fixed, single-line fixture, before CIF parsing."""
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

rows = Path("examples/paired.cif").read_text().splitlines()[6:]
groups = defaultdict(list)
for row in rows:
    atom, occupancy, assembly, group = row.split()
    groups[assembly, group].append(Decimal(occupancy.split("(")[0]))
print("atom count", len(rows))
print("naive row sum", sum(x for values in groups.values() for x in values))
assert all(len(set(values)) == 1 for values in groups.values())
total = sum(values[0] for values in groups.values())
print("declared-group sum", total)
assert total == 1
