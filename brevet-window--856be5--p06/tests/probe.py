"""Independent arithmetic check, run before implementing the application."""
from decimal import Decimal as D, ROUND_HALF_UP
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import json
from pathlib import Path

def nearest_minute(n):
    return int(n.quantize(D(1), rounding=ROUND_HALF_UP))

for km, expected in [(92, (162, 368)), (307, (554, 1228)), (600, (1128, 2400))]:
    fast = D(min(km, 200)) / 34 + D(min(max(km-200, 0), 200)) / 32 + D(max(km-400, 0)) / 30
    actual = (nearest_minute(fast * 60), km * 4)
    assert actual == expected
    print(f"Historical integer-km anchor {km}: {actual} min")
parts = [D(200) / 34 * 60, D(4) / 32 * 60]
assert (nearest_minute(sum(parts)), sum(map(nearest_minute, parts))) == (360, 361)
print("204 km: one final rounding 360 min; per-segment rounding 361 min")
for value, expected in [("2026-03-08T01:30-05:00", "03:30 -0400"), ("2026-11-01T01:30-04:00", "01:30 -0500")]:
    t = datetime.fromisoformat(value).astimezone(timezone.utc) + timedelta(hours=1)
    assert t.astimezone(ZoneInfo("America/New_York")).strftime("%H:%M %z") == expected
    print(f"One elapsed hour from {value} lands on {expected}")
data = json.loads((Path(__file__).resolve().parents[1] / "evidence/rusa-api.json").read_text())
for row in data["response"]["CONTROLS"]:
    print(row["CONTROL_NAME"], row["RELATIVE_OPEN"], row["RELATIVE_CLOSE"])
