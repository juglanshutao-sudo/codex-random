"""Verify the original local meeting and its moved UTC export use one key."""
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

zone = ZoneInfo('America/New_York')
local = datetime(2026, 3, 2, 9, tzinfo=zone)
start = local + timedelta(days=7)
export_id = datetime(2026, 3, 9, 13, tzinfo=timezone.utc)
new_start = datetime(2026, 3, 10, 15, tzinfo=timezone.utc)
assert start == export_id and start != new_start
assert (start.astimezone(timezone.utc)-local.astimezone(timezone.utc)).total_seconds()/3600 == 167
print(f'{local.isoformat()} -> {start.isoformat()}: 167 elapsed hours')
print(f'Original key {export_id.isoformat()}, actual start {new_start.isoformat()}')
