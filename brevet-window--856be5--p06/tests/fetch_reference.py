"""Read-only observation of the RBA Resources calculator, no credentials."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

distances = ["55.1 miles", "55.9 miles", "92km", "199.5km", "204km", "307km", "401km", "497.5km"]
params = dict(event_distance="600km", start_date="2026-07-06", start_time="05:00",
              controls=json.dumps([{"DISTANCE": d, "NAME": d} for d in distances]))
url = "https://rusa.jkassen.org/time/rusa-time-api.php?" + urlencode(params)
with urlopen(url, timeout=20) as response:
    payload = json.load(response)
assert payload["META"]["API_VERSION"] == 2 and not payload["META"]["ERROR"]
print(json.dumps({"query": url, "response": payload}, indent=2))
