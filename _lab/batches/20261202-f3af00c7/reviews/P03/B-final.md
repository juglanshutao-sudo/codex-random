# P03 Deal Bias — final independent method review B

2026-12-03 UTC · Reviewer /root/review_b · Method, baselines, raw data and edge inputs · Batch 20261202-f3af00c7/create_batch

Frozen commit `c381cbe031ff7be922a52cc5c35f2910707b4caf`. I extracted a new isolated project tree with `python /tmp/f3-freeze.py c381cbe0 P03` and ran the workflows below there.

**Pass.** The V1 alternating-order sensitivity is implemented and the follow-up covers every balanced starting order. The finite three-point primary claim survives the scope test.

**Reproduction.** I ran `python -B -m unittest discover -s tests -q` (9 passed), `python -B deal_bias.py --out reviewer_result`, and `python -B order_sweep.py --out reviewer_orders`. Both result trees matched their published examples byte-for-byte. The [V1 exact enumerator](B-v1.md) independently matched all 102 registered joint TVs and recovered snake minus cyclic = +1115/7392 for alternating RBRBRBRBRBRB at q=1/2.

**Independent check of the 924-order extension.** I constructed 4,096 forward permutation rows by first picking each cut, then all interleavings in that layer. For each balanced input deck I explicitly arranged the colors into each output order and counted A and B reds using position templates; conservation determines C. I accumulated each distribution with integer word weights for all three q values and calculated half the L1 distance from the exact hypergeometric control. Unlike the project implementation, this audit keeps all interleaving rows and constructs every dealt color arrangement. All 5,544 individual distances (both rules over 2,772 deck-parameter pairs) and all 2,772 signed differences matched exactly. Snake/cyclic winner totals were 264/660 at 1/4, 402/522 at 1/2, and 264/660 at 3/4, with no ties.

**Scope.** These are exact counts over a finite population of equally counted color orders. The frequency under a real dealer's starting distribution and any actual game advantage require different evidence. The original ordered-block example and the extension answer different questions, and the README explains both. This review found no remaining material method issue.

## Additional independent check source

Run from the extracted project root after creating the indicated reviewer outputs.

```python
import csv,itertools
from collections import Counter
from fractions import Fraction as F
from math import comb
import numpy as np
records=list(csv.DictReader(open('reviewer_orders/orders.csv')))
by={(r['deck'],F(r['q'])):r for r in records}
perms=[];cuts=[]
for k in range(13):
 for pos in itertools.combinations(range(12),k):
    left=set(pos);a=iter(range(k));b=iter(range(k,12));perms.append([next(a if j in left else b) for j in range(12)]);cuts.append(k)
perm=np.array(perms,dtype=np.int8);cut=np.array(cuts,dtype=np.int64);qs=[F(1,4),F(1,2),F(3,4)]
# Precompute each raw forward permutation, keeping individual outcomes.
weight=[q.numerator**cut*(q.denominator-q.numerator)**(12-cut) for q in qs]
f=np.array([comb(4,a)*comb(4,b)*comb(4,6-a-b) if 0<=6-a-b<=4 else 0 for a in range(5) for b in range(5)])
decks=sorted({r['deck'] for r in records});assert len(decks)==924 and len(by)==2772
tot=Counter()
for deck in decks:
    colors=np.array([c=='R' for c in deck],dtype=np.int8)[perm]
    for template,col in [('ABCCBAABCCBA','snake_tv'),('ABCABCABCABC','cyclic_tv')]:
        t=np.array(list(template))
        key=5*colors[:,t=='A'].sum(axis=1)+colors[:,t=='B'].sum(axis=1)
        for q,w in zip(qs,weight):
            # Raw integer weights sum to at most 4^12; these integers fit exactly in float64.
            bins=np.bincount(key,weights=w,minlength=25).astype('int64');den=q.denominator**12
            val=F(int(abs(924*bins-den*f).sum()),2*924*den)
            assert val==F(by[deck,q][col])
    for q in qs:
        r=by[deck,q];delta=F(r['snake_tv'])-F(r['cyclic_tv'])
        assert delta==F(r['snake_minus_cyclic']);tot[q,'snake' if delta<0 else 'cyclic' if delta>0 else 'tie']+=1
print('deck-q pairs',len(by),'individual distances',len(by)*2,'wins',tot)
```
