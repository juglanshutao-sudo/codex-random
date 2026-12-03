from datetime import datetime as D, timezone
from zoneinfo import ZoneInfo
z = ZoneInfo("America/New_York")
for date in ("2026-03-08","2026-11-01"):
    a = D.fromisoformat(date+"T00:00").replace(tzinfo=z).astimezone(timezone.utc)
    b = D.fromisoformat(date+"T04:00").replace(tzinfo=z).astimezone(timezone.utc)
    h = (b-a).total_seconds()/3600
    print(date, h, "hours at 50 lux:", 50*h, "lux hours")
# A 10->50 ramp over two hours, sampled inside only, first/last .5h clipped.
print("clipped trapezoid", (20+40)/2*1, "lux hours")
# 2h gap at curator's [3,80] lux plus 1h observed 50 lux.
print("missing 2h",tuple(50+2*x for x in (3,80)))
