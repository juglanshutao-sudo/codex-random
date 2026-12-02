# P03 Deal Bias — independent method review B, V1

2026-12-02 UTC · Reviewer /root/review_b · Method, baselines, raw artifacts and edge inputs · Batch 20261202-f3af00c7/create_batch

Frozen commit `7695ce8a74004e1910cb1d84980c95a15f490c79`. I extracted this project alone using `python /tmp/f3-freeze.py 7695ce8a P03` and ran the following checks inside that snapshot.

**Disposition.** Pass for the finite registered claim and the method implementation. A reversal under a different starting order gives a useful executable scope check.

**Execution.** `python -B -m unittest discover -s tests -q` passed five tests. `python -B deal_bias.py --out reviewer_result` followed by `diff -qr reviewer_result examples/registered` returned exit 0. I independently enumerated each cut k and chose its k output positions by combinations, then dealt the red cards to each template. For the fair control, I enumerated all 924 six-red-position subsets in 12 slots and projected each onto the three named seats. For both starting orders and three rules I weighted cut layers by their exact rational word probabilities at the 17 grid points. All 102 joint TVs in rank.csv matched exactly. Endpoint mass remained concentrated on the input deal, as expected.

**Metrics and controls.** Snake minus cyclic at 1/4, 1/2 and 3/4 was −33225/1048576, −38807/473088 and −33225/1048576. The endpoint and neighboring 1/16 and 15/16 ties are visible in differences.csv. Reverse order here complements every color. Counting those points as independent experiments would duplicate evidence. The README correctly confines the result to three prespecified points, one forward interleave, named seats and a joint color-count metric. This finite comparator and the fair multivariate distribution agree with the stated GSR and dealing references; no bridge-game advantage follows.

**Counterexample and enhancement.** `python -B deal_bias.py --deck RBRBRBRBRBRB --q 1/2 --no-reverse --out reviewer_alternating` returned exit 0 and `input,1/2,1115/7392` in differences.csv. My separate combination enumerator gave the same positive sign. At the central parameter and the same number of cards/red cards/seats, cyclic beats snake when the input colors alternate. Publishing that single command alongside the finite conclusions would make the starting-order dependence concrete. It is an exploratory sensitivity case and does not invalidate the fixed-deck result.

## Independent check source

After the main workflow above, run this source from the project root with `PYTHONPATH=. python -B`.

```python
import csv,itertools,collections
from fractions import Fraction as F
from math import comb
names=('cyclic','snake','block')
templates=('ABCABCABCABC','ABCCBAABCCBA','AAAABBBBCCCC')
def outcomes(deck,template):
    layers=[]
    for k in range(len(deck)+1):
        counts=collections.Counter()
        for left in itertools.combinations(range(len(deck)),k):
            left=set(left); l=iter(deck[:k]);r=iter(deck[k:]);hand=[0,0,0]
            for j,s in enumerate(template):
                card=next(l if j in left else r)
                hand[ord(s)-65]+=card=='R'
            counts[tuple(hand)]+=1
        layers.append(counts)
    return layers
def baseline(template):
    fair=collections.Counter()
    for red in itertools.combinations(range(12),6):
        fair[tuple(sum(template[j]==s for j in red) for s in 'ABC')]+=F(1,924)
    return fair
def evaluate(q,layers,fair):
    law=collections.Counter()
    for k,layer in enumerate(layers):
        for x,w in layer.items():law[x]+=q**k*(1-q)**(12-k)*w
    assert sum(law.values())==1
    return sum(abs(law[x]-fair[x]) for x in fair)/2
facts=list(csv.DictReader(open('reviewer_result/rank.csv')));i=0
for deck,start in [('R'*6+'B'*6,'input'),('B'*6+'R'*6,'reversed')]:
    for name,t in zip(names,templates):
        layers=outcomes(deck,t);fair=baseline(t)
        for a in (r for r in facts if r['start']==start and r['rule']==name):
            assert evaluate(F(a['q']),layers,fair)==F(a['joint_tv']);i+=1
print('independent exact joint TV',i)
for deck in ('RBRBRBRBRBRB','RBBRRBRBBRRB'):
    d=[evaluate(F(1,2),outcomes(deck,t),baseline(t)) for t in templates[:2]]
    print(deck,'joint D at q=.5',d[1]-d[0])
```
