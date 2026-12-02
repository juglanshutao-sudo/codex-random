"""Convert actual public release dates to exact successive difference constraints."""
import csv
from datetime import date
import json
from pathlib import Path

with Path(__file__).with_name("pep745.csv").open() as source:
    rows = [(row["event"], date.fromisoformat(row["date"])) for row in csv.DictReader(source)]
constraints = []
for (a, start), (b, end) in zip(rows, rows[1:]):
    days = (end - start).days
    constraints.append({"id": f"{a}-{b}", "from": a, "to": b, "min": days, "max": days})
print(json.dumps({"events": [v for v, _ in rows], "origin": rows[0][0],
                  "constraints": constraints}, indent=2))
