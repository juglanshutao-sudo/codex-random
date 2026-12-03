# P03 · Final independent reproduction

2026-12-03 UTC · agent `/root/review_c`, original reviewer C · batch `20261202-f3af00c7` · frozen Git commit `c381cbe031ff7be922a52cc5c35f2910707b4caf`.

I ran `python /tmp/f3-freeze.py c381cbe031ff7be922a52cc5c35f2910707b4caf P03` and worked in the extracted archive.

**PASS.** All nine tests passed. Default output, the six-card example, the 924-order exploration and the event-witness CSV reproduced byte for byte. My independent conditional-cut dynamic program replicated all 1,938 rows of registered joint/fair probabilities and all 36 six-card rows exactly. At q=1/2, RRRBRB still gives snake minus cyclic = +19/960 for both starting orientations. The rewritten opening correctly describes contiguous packets followed by interleaving.

For each possible balanced 12-card starting order I also vectorized the direct packet-to-seat assignment, scored each of the 4,096 interleavings, and compared the exact TV fraction for both rules to every exploratory line. All 2,772 pairs matched. Snake wins for 264, 402, 264 of 924 decks at q=1/4, 1/2, 3/4 respectively; cyclic wins the remainder without ties. The default q=1/16 tie coexists with differing joint laws. These are finite projections after one modeled shuffle. Averaging all starting orders equally need not match actual play.

```sh
python -B -m unittest discover -s tests -q
python -B deal_bias.py --out /tmp/f3cf3-reproduced
python -B deal_bias.py --deck RRRBRB --q 1/2 --out /tmp/f3cf3-counter
python -B order_sweep.py --out /tmp/f3cf3-orders
python -B scope_check.py --out /tmp/f3cf3-witness.csv
diff -qr examples/registered /tmp/f3cf3-reproduced
diff -qr examples/six-card /tmp/f3cf3-counter
diff -qr examples/all-orders /tmp/f3cf3-orders
cmp examples/scope_witness.csv /tmp/f3cf3-witness.csv
```

## Independent programs

I reran the complete independently written Python block in [C-v1.md](C-v1.md) against the fresh outputs above, replacing its output prefix `/tmp/f3c` with `/tmp/f3cf`. I then ran the following independent final checks from the project directory with `OPENBLAS_NUM_THREADS=1 python -B`.

```python
import csv,itertools,math
import numpy as np
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
N=12;idx=np.arange(1<<N);bits=(idx[:,None]>>np.arange(N))&1
K=bits.sum(axis=1)
positions=np.where(bits,np.cumsum(bits,axis=1)-1,K[:,None]+np.cumsum(1-bits,axis=1)-1)
L=np.array([i.bit_count() for i in range(4096)])
rules=['ABCCBAABCCBA','ABCABCABCABC']
masks=[[(1<<positions[:,[i for i,c in enumerate(r) if c==z]]).sum(axis=1) for z in 'AB'] for r in rules]
qs=[F(1,4),F(1,2),F(3,4)]
weights={q:q.numerator**K*(q.denominator-q.numerator)**(N-K) for q in qs}
fair=np.array([math.comb(4,a)*math.comb(4,b)*math.comb(4,6-a-b) if 0<=6-a-b<=4 else 0 for a in range(5) for b in range(5)])
rows={(r['deck'],F(r['q'])):r for r in csv.DictReader(open('/tmp/f3cf3-orders/orders.csv'))}
counts=Counter()
for red in itertools.combinations(range(N),6):
    d=sum(1<<i for i in red);deck=''.join('R' if i in red else 'B' for i in range(N)); both={}
    for q in qs:
        ds=[]
        for a,b in masks:
            event=L[a&d]*5+L[b&d]
            hist=np.bincount(event,weights=weights[q],minlength=25).astype('int64')
            num=int(np.abs(924*hist-fair*q.denominator**N).sum())
            ds.append(F(num,2*924*q.denominator**N))
        record=rows[deck,q]
        assert [F(record[k]) for k in ['snake_tv','cyclic_tv']]==ds
        counts[q,'snake' if ds[0]<ds[1] else 'cyclic' if ds[0]>ds[1] else 'tie']+=1
print('all',len(rows),'exact TV pairs matched',counts)
```
