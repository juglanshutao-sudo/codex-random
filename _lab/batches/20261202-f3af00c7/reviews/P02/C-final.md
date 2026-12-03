# P02 · Final independent reproduction

2026-12-03 UTC · agent `/root/review_c`, original reviewer C · batch `20261202-f3af00c7` · frozen Git commit `c381cbe031ff7be922a52cc5c35f2910707b4caf`.

I ran `python /tmp/f3-freeze.py c381cbe031ff7be922a52cc5c35f2910707b4caf P02` and worked in the extracted archive.

**PASS.** All 10 tests passed. Registered and exploratory CSV, JSON and Markdown outputs reproduced byte for byte. My original free-site bitmask recursion reproduced exact differences 25/3 and 20/27 percentage points, all four registered layout expectations and both sampled intervals reconstructed from the 4,800 trials. It again gave 5/126 percentage points for m=8 (uniform even minus odd).

I independently checked the exploration's full terminal distributions with a different algorithm. Conditional on the first dimer at edge i, convolve the two independent remaining subpath laws, add two occupied sites, and average over i. Convolving over all eight gaps matched every one of the 69 probability entries for nine layouts. Rebinning 10,800 trial rows matched every frequency. Every exact variance agreed. The matched-variance contrast at m=4 gives 55/6 points; m=8 gives 5/81 points despite its negative simulated estimate −0.1615. This resolves the original scale question while retaining the counterexample. The parity-matched comparison still changes fourth moments. The figures describe these specified gap vectors.

```sh
python -B -m unittest discover -s tests -q
python -B dimer.py study --out /tmp/f3cf2-reproduced
python -B dimer.py explore --out /tmp/f3cf2-explore
diff -qr examples/registered /tmp/f3cf2-reproduced
diff -qr examples/exploratory /tmp/f3cf2-explore
```

## Independent programs

I reran the complete independently written Python block in [C-v1.md](C-v1.md) against the fresh outputs above, replacing its output prefix `/tmp/f3c` with `/tmp/f3cf`. I then ran the following independent final checks from the project directory with `OPENBLAS_NUM_THREADS=1 python -B`.

```python
import csv,json
from fractions import Fraction as F
from collections import Counter
from functools import cache
from pathlib import Path
def conv(a,b):
    out=Counter()
    for i,x in a.items():
        for j,y in b.items():out[i+j]+=x*y
    return out
@cache
def law(n):
    if n<2:return {0:F(1)}
    out=Counter()
    for i in range(n-1):
        for k,p in conv(law(i),law(n-i-2)).items():out[k+2]+=p/(n-1)
    return out
s=json.loads(Path('/tmp/f3cf2-explore/summary.json').read_text());rr=list(csv.DictReader(open('/tmp/f3cf2-explore/trials.csv')))
N=0
for r in s['layouts']:
    p={0:F(1)}
    for n in r['gaps']:p=conv(p,law(n))
    domain=r['terminal_distribution'];outcomes=domain['outcomes'];assert p=={o['sites']:F(o['probability']) for o in outcomes}
    obs=Counter(int(x['occupied_sites']) for x in rr if x['layout']==r['label'])
    assert obs==Counter({o['sites']:o['draws'] for o in outcomes})
    mean=sum(k*v for k,v in p.items());v=sum((k-mean)**2*z for k,z in p.items())
    assert mean==F(r['exact_sites']) and v==F(domain['variance_sites_squared'])
    N+=len(outcomes)
print('exact terminal probabilities and raw bins',N,'for',len(s['layouts']),'layouts;',len(rr),'trials')
```
