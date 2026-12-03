"""Independent hand-computable case. A and B are the Cartesian x and y axes."""
from math import asin, atan2, degrees, radians, sin, cos, sqrt
import json

rows = []
for h in (30, 45, 60):
    x = y = sin(radians(h))
    margin = 1 - x*x - y*y
    solutions = []
    for z in ([sqrt(margin), -sqrt(margin)] if margin > 1e-14 else ([0.] if abs(margin) <= 1e-14 else [])):
        row = {"latitude": degrees(asin(z)), "longitude": degrees(atan2(y, x))}
        for name, lat in (("C", 30), ("D", 0)):
            p = radians(lat)
            t = radians(45)
            row[name] = degrees(asin(x*cos(p)*cos(t) + y*cos(p)*sin(t) + z*sin(p)))
        solutions.append(row)
    rows.append({"sight_A_B_deg": h, "squared_margin": margin, "solutions": solutions})
assert [len(r["solutions"]) for r in rows] == [2, 1, 0]
assert all(abs(row[k]-v) < 1e-10 for row, v in zip(rows[0]["solutions"], (75, 15)) for k in ("C",))
assert all(abs(row["D"]-45) < 1e-10 for row in rows[0]["solutions"])
print(json.dumps(rows, indent=2))
