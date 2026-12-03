"""Small, independent DST and qualifier experiment on official records."""
import json
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

data = Path(__file__).resolve().parents[2] / 'data'
zone = ZoneInfo('America/New_York')
observations = json.loads((data / 'fall-window.geojson').read_text())['features']
instants = [datetime.fromisoformat(f['properties']['time']) for f in observations]
wall = [t.astimezone(zone).strftime('%H:%M') for t in instants]
ice = json.loads((data / 'ice.geojson').read_text())['features'][0]['properties']
def midnight(day):
    return datetime.combine(day, datetime.min.time(), zone).astimezone(timezone.utc)
result = dict(utc_keys=len(set(instants)), wall_keys=len(set(wall)),
              repeated_rows=sum(wall.count(t) > 1 for t in wall),
              two_ones=[str(t.astimezone(zone)) for t in instants if t.astimezone(zone).strftime('%H:%M') == '01:00'],
              flow=[ice['value'], ice['unit_of_measure'], ice['approval_status'], ice['qualifier']])
for day in [date(2024, 3, 10), date(2024, 11, 3)]:
    result[str(day)] = (midnight(day + timedelta(days=1)) - midnight(day)).total_seconds() / 3600
print(json.dumps(result, indent=2))
assert [result[k] for k in ('utc_keys','wall_keys','repeated_rows')] == [21,17,8]
assert list(result.values())[-2:] == [23,25]
assert result['flow'] == ['34.9', 'ft^3/s', 'Approved', ['ESTIMATED','ICE']]
