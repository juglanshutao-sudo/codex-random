"""V0: inspect both interpretations before selecting a policy."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

for name, local in [
    ("America/Chicago", "2024-03-10T02:15"),
    ("Australia/Lord_Howe", "2024-10-06T02:15"),
    ("America/New_York", "2024-11-03T01:30"),
    ("Asia/Kathmandu", "2024-11-03T01:30"),
]:
    wall = datetime.fromisoformat(local)
    zone = ZoneInfo(name)
    candidates = set()
    print(name, local)
    for fold in (0, 1):
        utc = wall.replace(tzinfo=zone, fold=fold).astimezone(timezone.utc)
        back = utc.astimezone(zone)
        if back.replace(tzinfo=None) == wall:
            candidates.add(utc)
        print(f"  fold={fold} {utc.isoformat()} -> {back.isoformat()}")
    print(f"  distinct valid instants = {len(candidates)}")
