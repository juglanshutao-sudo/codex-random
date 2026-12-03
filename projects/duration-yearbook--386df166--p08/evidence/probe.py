"""First feasibility experiment. Only standard-library calendar + median oracle."""
import csv
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import median

sample = Path(__file__).resolve().parents[1] / "examples" / "usgs-01491000.csv"
years = defaultdict(dict)
with sample.open(newline="") as source:
    for row in csv.DictReader(source):
        day = date.fromisoformat(row["time"])
        year = day.year + (day.month >= 10)
        assert day not in years[year] and row["approval_status"] == "Approved"
        years[year][day] = float(row["value"])
valid = []
for year, values in sorted(years.items()):
    start, end = date(year - 1, 10, 1), date(year, 9, 30)
    calendar = {start + timedelta(days=i) for i in range((end-start).days + 1)}
    print(year, "present", len(values), "expected", len(calendar), "missing", len(calendar - values.keys()))
    if values.keys() == calendar:
        valid.append(list(values.values()))
assert [len(series) for series in valid] == [365, 365, 365, 366]
pooled = median(v for series in valid for v in series)
typical = median(median(series) for series in valid)
assert pooled != typical
print("Q50 pooled", pooled, "Q50 typical", typical)
