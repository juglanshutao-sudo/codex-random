"""Recount paired coverage from raw maxima, then test the public CSV entry point."""
from collections import Counter
import csv
from decimal import Decimal
import gzip
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def integral(z, split, rates):
    return min(z, split)*rates[0] + max(0., z-split)*rates[1]


project = Path(sys.argv[1]).resolve()
cfg = json.loads((project/'data/scenarios.json').read_text())
spec = {s['name']:s for s in cfg['scenarios']}
tallies = Counter()
with gzip.open(project/'evidence/maxima.csv.gz', 'rt') as f:
    for row in csv.DictReader(f):
        name, n, z = row['scenario'], int(row['n']), float(row['highest_m'])
        for method, rates in [('metres',(1,1)), ('effort',spec[name]['effort'])]:
            key = name, n, method
            mass = integral(z, cfg['split_m'], rates)
            q = cfg['alpha']**(1/n)
            tallies[key,'covered'] += mass >= q*integral(cfg['truth_m'], cfg['split_m'], rates)
            tallies[key,'outside'] += mass > q*integral(cfg['top_m'], cfg['split_m'], rates)
            tallies[key,'repeats'] += 1
for row in csv.DictReader((project/'evidence/coverage.csv').open()):
    name, n, method = row['scenario'], int(row['n']), row['method']
    key = name, n, method
    for field in ['covered','outside','repeats']:
        assert tallies[key,field]==int(row[field])
    if n==8:
        print(name, method, "cover",tallies[key,'covered'], "beyond",tallies[key,'outside'])
print("24 method-condition rows verified from maxima by comparing cumulative masses")
with TemporaryDirectory() as tmp:
    p = Path(tmp)
    (p/'effort.csv').write_text("lower_m,upper_m,effort_per_m\n0,1,1\n1,101,1e-16\n")
    for z in ['0.500000000000002','0.500000000000007']:
        (p/'fossils.csv').write_text(f"height_m\n{z}\n")
        result = subprocess.run([sys.executable, str(project/'lastbed.py'), str(p/'effort.csv'),
                                 str(p/'fossils.csv'),'--alpha','.5'], capture_output=True, text=True)
        expected = 1 + (Decimal(z)*2-1) / Decimal('1e-16')
        print("highest", z, "decimal reference", expected if expected <= 101 else 'beyond', "CLI", result.returncode,
              json.loads(result.stdout)['upper']['effort'] if result.returncode==0 else result.stderr.strip())
