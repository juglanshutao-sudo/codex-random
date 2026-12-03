"""Prototype: examine the source fields and integrate a known full-data slice."""
import json
import math
from pathlib import Path

rows = Path("data/AQM00091765_2026010100.txt").read_text().splitlines()
points = []
for line_number, line in enumerate(rows[1:], 2):
    p = int(line[9:15]) / 100
    if not 500 <= p <= 1000:
        continue
    t, dd = int(line[22:27]), int(line[34:39])
    assert min(t, dd) > -8888
    td = (t - dd) / 10
    e = 6.112 * math.exp(17.67 * td / (td + 243.5))
    points.append((line_number, p, td, 0.622 * e / (p - e)))
integrals = [(a[1] - b[1]) * 100 * (a[3] + b[3]) / (2 * 9.80665)
             for a, b in zip(points, points[1:])]
print(json.dumps(dict(header=rows[0], raw_first=rows[1], raw_levels=len(rows)-1,
                      field_order=["line", "p_hpa", "Td_degC", "r_kg_per_kg"],
                      first_three=points[:3], last=points[-1], intervals=len(integrals),
                      first_contribution_mm=integrals[0], integral_mm=sum(integrals)), indent=2))
