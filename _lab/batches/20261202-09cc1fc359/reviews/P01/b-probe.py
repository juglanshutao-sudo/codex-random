"""Run in the project directory after replay to independent-rerun."""
import csv
import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from partitions import counts, unrank


def shapes(target, highest):
    if target == 0:
        yield ()
    for largest in range(1, min(target, highest) + 1):
        for prefix in shapes(target-largest, largest):
            yield prefix + (largest,)


for n in range(19):
    for k in range(n+1):
        rows = counts(n, k)
        expected = set(shapes(n, k))
        generated = {tuple(unrank(rows, n, rank)) for rank in range(rows[-1][n])}
        assert len(expected) == rows[-1][n] and expected == generated
print("independent restricted enumeration and unranking: 190 grids, n=0..18")

raw = list(csv.DictReader(open('evidence/raw.csv')))
generated = list(csv.DictReader(open('independent-rerun/raw.csv')))
cols = [k for k in raw[0] if k not in ('build_ns','sample_ns','total_ns')]
assert len(raw) == len(generated) == 900
assert all(a[k] == b[k] for a,b in zip(raw, generated) for k in cols)
from collections import defaultdict
groups = defaultdict(dict)
for r in raw:
    groups[r['n'],r['tilt'],r['batch'],r['block']][r['method'],r['k']] = int(r['total_ns'])
wins = {}
for (n,t,b,block), methods in groups.items():
    for k in (1,2,4,8):
        faster = methods['window',str(k)] < min(methods['whole','0'],methods['dp',n])
        wins.setdefault((n,t,b,k), []).append(faster)
dual = [key for key, flags in wins.items() if len(flags)==6 and all(flags)]
print("matching seeded columns:",cols,"raw rows:", len(raw), "archived six-block wins:", len(dual))
print("archived primary both-baseline wins:", [x for x in dual if (x[0],x[1],x[3]) == ('128','central',4)])

with tempfile.TemporaryDirectory() as out:
    target=Path(out)/'raw.csv'
    for changed,value in [('q','1/42'),('position','99')]:
        copy=[r.copy() for r in raw]
        copy[0][changed]=value
        with target.open('w') as f:
            w=csv.DictWriter(f,fieldnames=copy[0]); w.writeheader(); w.writerows(copy)
        call=subprocess.run([sys.executable,'-B','analyze.py','--input',out],capture_output=True,text=True)
        print("tampered",changed,"exit:",call.returncode,"first error:",call.stderr.splitlines()[-1:] or "none")
