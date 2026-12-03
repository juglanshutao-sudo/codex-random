"""Compare a single-meter public sample with an independent equal-cadence oracle."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime

xml_path, report_path = sys.argv[1:]
raw = open(xml_path, 'rb').read()
root = ET.fromstring(raw)
report = json.load(open(report_path))
origin = int(datetime.fromisoformat(report['origin']).timestamp())
width = report['minutes'] * 60
groups = defaultdict(list)
for b in root.findall('.//{*}IntervalBlock'):
    begin = int(b.findtext('{*}interval/{*}start'))
    limit = begin + int(b.findtext('{*}interval/{*}duration'))
    for row in b.findall('{*}IntervalReading'):
        t = int(row.findtext('{*}timePeriod/{*}start'))
        dt = int(row.findtext('{*}timePeriod/{*}duration'))
        val = int(row.findtext('{*}value'))
        groups[t - (t - origin) % width].append((t, dt, val, begin <= t < t + dt <= limit))

result = {}
for t, rows in groups.items():
    cadence = rows[0][1]
    if (width % cadence == 0 and all(v[1] == cadence and v[3] for v in rows)
            and sorted(v[0] for v in rows) == list(range(t, t + width, cadence))):
        result[t] = sum(v[2] for v in rows)
observed = {int(datetime.fromisoformat(r['start']).timestamp()): int(r['wh']) for r in report['ranking']}
assert report['multiplier'] == 0 and result == observed
print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(), readings=report['reading_count'],
                      fixed_minutes=report['minutes'], origin=report['origin'],
                      independent_complete_matches=len(result), tied_peaks=len(report['peak_starts']),
                      first_peak=report['ranking'][0], excluded=report['excluded']),
                 indent=2, ensure_ascii=False))
