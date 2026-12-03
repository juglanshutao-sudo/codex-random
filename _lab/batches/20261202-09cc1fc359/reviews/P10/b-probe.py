"""Compare exact formulas against reflection archive and demonstrate a floating threshold discrepancy."""
import csv
import gzip
import json
import subprocess
import sys
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

base=Path('evidence')
for filename in ['validation.csv.gz','sensitivity.csv.gz','confusion.csv','summary.json']:
    assert (base/filename).read_bytes()==(Path('independent-rerun')/filename).read_bytes()
print('validation, sensitivity, confusion, summary byte-identical')
with gzip.open(base/'validation.csv.gz','rt') as file:
    counts=Counter()
    for row in csv.DictReader(file):
        h,k,l=[int(row[x]) for x in 'hkl']
        centering_zero=(row['lattice']=='I' and (h+k+l)%2!=0 or row['lattice']=='F' and len({h%2,k%2,l%2})!=1)
        assert (row['category']=='lattice-zero')==centering_zero
        counts[row['category']]+=1
print('all centering rules checked:',dict(counts))
with gzip.open(base/'sensitivity.csv.gz','rt') as file:
    rows=list(csv.DictReader(file))
deltas=set()
for r in rows:
    d=Q(r['delta']); odd=int(r['h'])%2!=0
    predicted=(d/(2+d))**2 if odd else Q(1)
    assert predicted==Q(r['relative'])
    deltas.add(d)
print('all analytic relative intensities checked:',len(rows),'delta values:',len(deltas))
call=subprocess.run([sys.executable,'-B','bragg.py','inspect','examples/body.json','1','0','0','--threshold','1e-40'],capture_output=True,text=True,check=True)
for line in call.stdout.splitlines():
    if line.split()[:1] in (['direct_relative'],['category'],['exact_threshold_zero'],['float_threshold_zero']):print(line)
