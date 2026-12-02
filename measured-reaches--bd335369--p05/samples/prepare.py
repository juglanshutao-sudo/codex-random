"""Convert the bundled USGS snapshot to the public input format."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
flows = json.loads((ROOT / 'source/flowlines.json').read_text())
station = json.loads((ROOT / 'source/nwis-event.json').read_text())
with (ROOT / 'routes.csv').open('w', newline='') as out:
    rows = csv.writer(out, lineterminator='\n')
    rows.writerow(['route', 'part', 'seq', 'lon', 'lat', 'm'])
    for flow in flows['features']:
        attrs = flow['attributes']
        for path_id, path in enumerate(flow['geometry']['paths'], 1):
            part = f"{attrs['permanent_identifier']}.{path_id}"
            for i, (x, y, m) in enumerate(path, 1):
                rows.writerow([attrs['reachcode'], part, i, x, y, m])
with (ROOT / 'events.csv').open('w', newline='') as out:
    rows = csv.writer(out, lineterminator='\n')
    rows.writerow(['id','route','type','from_m','to_m','note'])
    route = station['attributes']['REACHCODE']
    rows.writerow(['NWIS-1', route, 'point', station['attributes']['MEASURE'], '',
                   'USGS NHD point event OBJECTID 1'])
    rows.writerow(['field-1', route, 'line', 85, 59, 'Synthetic inspection, downstream'])
    rows.writerow(['field-2', route, 'line', 90, 110, 'Synthetic partial coverage'])
    rows.writerow(['field-3', route, 'point', -1, '', 'Synthetic out-of-range check'])
