"""Independent V0 probe: only the first Logan rating segment, no CLI."""
from pathlib import Path
import csv
import io
import json
import math

root = Path(__file__).resolve().parents[1] / 'examples/logan'
def rows(kind):
    lines = [s for s in (root / f'USGS.10109000.{kind}.rdb').read_text().splitlines()
             if s and not s.startswith('#')]
    return list(csv.DictReader(io.StringIO('\n'.join(lines[1:])), fieldnames=lines[0].split('\t'), delimiter='\t'))[1:]

base = rows('base')
expanded = rows('exsa')
oracle = {float(r['INDEP']):float(r['DEP']) for r in expanded}
checks = []
for h in [2.41, 2.43, 2.60]:
    h0,h1 = [float(p['INDEP']) for p in base[:2]]
    q0,q1 = [float(p['DEP']) for p in base[:2]]
    corrected = h - 0.10
    f = math.log((corrected-1.20)/(h0-1.20))/math.log((h1-1.20)/(h0-1.20))
    est = q0*(q1/q0)**f
    assert abs(est-oracle[h]) <= 0.005, (est,oracle[h])
    checks.append({'gage_ft':h,'base_log_cfs':round(est,7),'published_exsa_cfs':oracle[h]})
print(json.dumps(checks, indent=2))
