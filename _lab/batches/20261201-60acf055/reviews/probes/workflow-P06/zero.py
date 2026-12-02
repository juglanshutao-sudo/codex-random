import csv, json, subprocess, sys
from pathlib import Path
root = Path(sys.argv[1])
d = Path(sys.argv[2]); d.mkdir()
cfg = json.loads((root/'examples/site.json').read_text())
(d/'site.json').write_text(json.dumps(cfg))
(d/'station.csv').write_text('clock,station_hpa\n2026-12-01T02:00:00+02:00,1024.130\n2026-12-01T02:05:00+02:00,1024.130\n')
(d/'well.csv').write_text('logged,absolute_kpa\n2026-12-01T00:00:00Z,102.413\n2026-12-01T00:01:00Z,102.413\n2026-12-01T00:02:00Z,102.412\n')
subprocess.run([sys.executable,'-B',str(root/'wellhead.py'),str(d/'site.json'),'--out',str(d/'out')],check=True)
with (d/'out/heads.csv').open() as f:
 for row in csv.DictReader(f):print(*[row[k] for k in ('status','differential_pa','head_m','flags')])
