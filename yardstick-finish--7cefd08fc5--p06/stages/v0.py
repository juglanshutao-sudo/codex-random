"""Minimum experiment: a local-PN normalisation, with explicit dated starts."""
from datetime import datetime, timedelta
from fractions import Fraction

starts = {"Blue": "2026-07-11T23:45:00", "Gold": "2026-07-11T23:52:00"}
observed = [
    ("North Light", "Blue", "2026-07-12T00:15:00", 3, 1000, "FIN"),
    ("Paper Gull", "Gold", "2026-07-12T00:14:00", 2, 1100, "FIN"),
    ("Kestrel", "Gold", None, 9, 1060, "RET"),
    ("Sea Glass", "Blue", "2026-07-12T00:13:55", 6, None, "FIN"),
]
eligible = [row for row in observed if row[5] == "FIN" and row[4]]
longest = max(row[3] for row in eligible)
assert longest == 3
for name, group, finish, laps, pn, _ in eligible:
    delta = datetime.fromisoformat(finish) - datetime.fromisoformat(starts[group])
    seconds = delta // timedelta(seconds=1)
    corrected = Fraction(seconds * longest * 1000, laps * pn)
    assert corrected == 1800
    print(f"{name} | {seconds}s × {longest}/{laps} × 1000/{pn} = {corrected}s")
print("RET and missing PN excluded before choosing the common 3 laps")
