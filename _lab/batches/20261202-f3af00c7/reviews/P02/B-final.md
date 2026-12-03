# P02 Dimer Parity — final independent method review B

2026-12-03 UTC · Reviewer /root/review_b · Method, baselines, raw data and edge inputs · Batch 20261202-f3af00c7/create_batch

Frozen commit `c381cbe031ff7be922a52cc5c35f2910707b4caf`. I extracted a new isolated project tree with `python /tmp/f3-freeze.py c381cbe0 P02` and ran the workflows below there.

**Pass.** Repeating the V1 output failure with `python -B dimer.py layout --gaps 4 --seeds 1 --reps 2 --out reviewer_result/report.md/nested` returned a specific parent-file diagnostic and exit 2. It left no nested output or stack trace. Inspecting save_output confirmed the three files are written to a sibling temporary directory and published with a single rename.

**Reproduction.** I ran `python -B -m unittest discover -s tests -q` (10 passed), `python -B dimer.py study --out reviewer_result`, and `python -B dimer.py explore --out reviewer_explore`. Both trees matched their checked-in examples byte-for-byte. The [V1 variance check](B-v1.md) recovered exact registered layout means 80/3, 24, 592/15 and 352/9 and all 4,800 unique trial keys.

**Exploratory control.** To check the added exact terminal distributions without importing the project's search algorithm, I enumerated every permutation of edges for each path length in the study, including the 9! orderings on the ten-site path. I convolved the resulting independent finite distributions across gaps. Every reported probability on each of the nine full-ring supports matched exactly, and all 10,800 trial occupancies matched the exported outcome-frequency bins. At means 4, 6 and 8, both matched comparison layouts have gap variance 1, but fourth central moments are 4 for the even layout and 1 for the odd. Their exact differences are 55/6, 185/189 and 5/81 percentage points. At mean 8 the sample point estimate has the opposite sign, as documented. At mean 6 the simulated interval misses the exact difference; the study keeps that result and the original seeds.

**Scope.** Exact results and Monte Carlo uncertainty use separate calculations. Matching variance rules out a simple mean/variance explanation for these layouts, but does not isolate parity from higher moments or establish a universal parity effect. This review found no open material issue within the documented finite blocked-ring model.

## Additional independent check source

Run from the extracted project root after creating the indicated reviewer outputs.

```python
from fractions import Fraction as F
from itertools import permutations
from collections import Counter
from functools import cache
from math import factorial
import json,csv,statistics,subprocess,sys
from pathlib import Path
out=Path('reviewer_result/report.md/nested')
p=subprocess.run([sys.executable,'-B','dimer.py','layout','--gaps','4','--seeds','1','--reps','2','--out',str(out)],capture_output=True,text=True)
assert p.returncode==2 and 'Traceback' not in p.stderr and not out.exists()
print('bad output parent',p.returncode,p.stderr.splitlines()[-1])
@cache
def law(n):
 e=n-1;counts=Counter()
 for perm in permutations(range(e)):
    occupied=0
    for i in perm:
        edge=3<<i
        if not occupied & edge:occupied |= edge
    counts[occupied.bit_count()]+=1
 return {k:F(v,factorial(e)) for k,v in counts.items()}
s=json.load(open('reviewer_explore/summary.json'))
raw=Counter((r['layout'],int(r['occupied_sites'])) for r in csv.DictReader(open('reviewer_explore/trials.csv')))
for row in s['layouts']:
 d={0:F(1)}
 for g in row['gaps']:
    out=Counter()
    for k,a in d.items():
        for h,b in law(g).items():out[k+h]+=a*b
    d=out
 t=row['terminal_distribution'];assert d=={o['sites']:F(o['probability']) for o in t['outcomes']}
 assert all(raw[row['label'],o['sites']]==o['draws'] for o in t['outcomes'])
 m=statistics.mean(row['gaps']);mom=[statistics.mean((i-m)**p for i in row['gaps']) for p in [2,4]]
 print(row['label'],str(mom),len(d))
print('raw trial count',sum(raw.values()))
```
