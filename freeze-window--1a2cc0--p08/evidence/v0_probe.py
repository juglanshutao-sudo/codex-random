"""Read only the standardized Madison sample; compare two proposed windows."""
import csv
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from statistics import median

file = Path(__file__).resolve().parents[1] / "examples" / "madison-2000-2024.csv"
with file.open(newline="") as stream:
    rows = list(csv.DictReader(stream))
groups = {}
for row in rows:
    day = date.fromisoformat(row["date"])
    assert day not in groups.setdefault(day.year, {})
    groups[day.year][day] = row
out = {"calendar_days":len(rows), "valid":0, "years":len(groups), "windows":{}}
spring, autumn, spans = [], [], []
for year, daily in groups.items():
    assert len(daily) == (date(year,12,31)-date(year,1,1)).days+1
    valid = {day:Decimal(row["tmin_c"]) for day,row in daily.items()
             if row["tmin_c"] and not row["qflag"].strip()}
    out["valid"] += len(valid)
    freeze = sorted(d for d,t in valid.items() if t <= 0)
    last = max(d for d in freeze if d.month <= 7)
    first = min(d for d in freeze if d.month >= 8)
    spring.append((last.month,last.day)); autumn.append((first.month,first.day))
    spans.append((first-last).days-1)
    for lower,upper in [("05-01","10-10"),("05-15","10-01")]:
        key = lower+"/"+upper
        totals = out["windows"].setdefault(key, {"clear":0, "freeze":0, "unknown":0})
        days = [d for d in daily if lower <= d.isoformat()[5:] <= upper]
        outcome = "freeze" if any(d in freeze for d in days) else (
            "clear" if all(d in valid for d in days) else "unknown")
        totals[outcome] += 1
assert out["valid"] == 9132 and out["years"] == 25
assert out["windows"]["05-01/10-10"]["clear"] < out["windows"]["05-15/10-01"]["clear"]
out["median_last_spring_month_day"]=sorted(spring)[12]
out["median_first_autumn_month_day"]=sorted(autumn)[12]
out["median_free_days"]=median(spans)
print(json.dumps(out,indent=2))
