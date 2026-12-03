"""Independent checks of the transition at x=2 and sampling of an off-grid pulse."""
import csv
import json
import math
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import tempfile

outdir = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as work:
    for literal in ('1.99999999999999999', '2', '2.00000000000000001', '4'):
        dest = Path(work)/literal
        run = subprocess.run([sys.executable,'-B',str(outdir/'reservoir.py'),'--ratios',literal,
                              '--until','4','--rain','0.1:0.2:1','--out',str(dest)], capture_output=True, text=True)
        if not (dest/'settings.json').exists():
            print(literal,run.returncode,run.stderr.splitlines()[-1]); continue
        run_data=json.loads((dest/'settings.json').read_text())
        with (dest/'summary.csv').open() as stream:
            pulse, storm = csv.DictReader(stream)
        x=Fraction(literal)
        theoretical=(2-x)*2*x/(2+x)**2
        print(literal, 'oracle_first_dry_sign', (theoretical>0)-(theoretical<0),
              'first_dry_end',pulse['first_dry_end'],'acceptance',run_data['acceptance_passed'])
        if literal == '4':
            peak=-math.expm1(-.1)
            with (dest/'steps.csv').open() as stream:
                sampled=max(float(row['q_end']) for row in csv.DictReader(stream)
                            if row['case']=='storm' and row['method']=='exact_event')
            print('peak_at_0.2h',peak,'largest_event_endpoint',sampled,'peak_missing_pct',100*(1-sampled/peak))
