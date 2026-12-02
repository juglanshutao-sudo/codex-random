"""Focused executable against the service-day comparison kernel."""
import json
import sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import calendar_decision, cancel, clock, seconds

day = date(2026, 12, 25)
stamp = seconds("25:05:00")
old = [(stamp, "moved-id"), (stamp, "spare"), (stamp, "stable")]
new = [(stamp, "new-id"), (stamp, "stable")]
result = cancel(old, new)
add = calendar_decision(day, None, ("1", 2))
remove = calendar_decision(day, (day, day, "1111111", 2), ("2", 3))
assert result == (2, [(stamp, "spare")], [])
assert add[0] and not remove[0] and clock(stamp) == "25:05:00"
print(json.dumps(dict(service_date=day.isoformat(), timestamp=stamp, before=old, after=new,
                      matched_removed_added=result, holiday_add=add, holiday_remove=remove), indent=2))
