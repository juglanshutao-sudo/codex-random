# P03 independent reproduction · V1

2026-12-02 UTC · reviewer C, agent `/root/review_c` · create_batch `20261202-f3af00c7` · immutable commit `7695ce8a74004e1910cb1d84980c95a15f490c79`.

I extracted the project with `python /tmp/f3-freeze.py 7695ce8a P03` and worked in that archive. The following commands run there with fresh output paths.

**Verdict.** The finite-deck, registered three-point comparison and published output pass independent reproduction. The advantage reverses for a valid custom input.

I read the preregistration and forward-deal implementation. Bayer–Diaconis supplies the cut/drop model, and the dealing references motivate the projection to three fixed hands. Here the biased cut weights and color starting deck are part of the question. My independent integer dynamic program conditions on cut size, memoizes remaining left/right positions, and accumulates possible seat totals directly. It never enumerates binary bit masks. I separately counted the fair law by choosing red positions. The published 1,938 rows across 102 start/rule/q combinations matched both laws exactly. All 36 rows for the separate six-card counterexample matched too.

```sh
python -B -m unittest discover -s tests -q
python -B deal_bias.py --out /tmp/f3c3-reproduced
diff -qr examples/registered /tmp/f3c3-reproduced
python -B deal_bias.py --deck RRRBRB --q 1/2 --out /tmp/f3c3-counter
cat /tmp/f3c3-counter/differences.csv
```

Five tests passed. All seven generated files matched the shipped versions bytewise. Default signed differences at 1/4, 1/2 and 3/4 are −33225/1048576, −38807/473088, −33225/1048576. The default 1/16 tie rules out a strict advantage across the grid. With deck RRRBRB at q=1/2 the difference becomes **+19/960** for both starting orientations. The README correctly confines its claim to the registered deck and q values. Its opening Chinese phrase about cutting into two interleaved packets is potentially confusing; the method section correctly specifies a contiguous cut followed by an interleave.

## Independently executed oracle

Run this Python program from the extracted project directory after the commands above. The outputs named in this listing are temporary reviewer outputs.

```python
from fractions import Fraction as F
from collections import Counter
from functools import cache
from itertools import combinations
from math import comb
from pathlib import Path
import csv,sys
def check(path,deck):
    R=Path(path)
    seen=0
    grouped={}
    for r in csv.DictReader((R/'joint.csv').open()):
        grouped.setdefault((r['start'],r['rule'],F(r['q'])),[]).append(r)
    n=len(deck); h=n//3
    rules={'snake':('ABCCBA'*h)[:n],'cyclic':'ABC'*h,'block':''.join(s*h for s in 'ABC')}
    for (start,rule,q),rs in grouped.items():
        seats=rules[rule]
        cards=deck if start=='input' else deck[::-1]
        @cache
        def dp(i,j,k):
            if i==k and j==n:return Counter({(0,0,0):1})
            result=Counter(); seat='ABC'.index(seats[i+j-k])
            for pos,count,ni,nj in [(i,k-i,i+1,j),(j,n-j,i,j+1)]:
                if not count:continue
                for x,w in dp(ni,nj,k).items():
                    y=list(x); y[seat]+=cards[pos]=='R'; result[tuple(y)]+=w
            return result
        law=Counter();fair=Counter()
        for k in range(n+1):
            w=q**k*(1-q)**(n-k)
            for x,count in dp(0,k,k).items():law[x]+=w*count
        for red in combinations(range(n),cards.count('R')):
            fair[tuple(sum(seats[i]==s for i in red) for s in 'ABC')]+=1
        for r in rs:
            x=tuple(int(r[s]) for s in 'ABC'); seen+=1
            assert law[x]==F(r['probability'])
            assert F(fair[x],comb(n,cards.count('R')))==F(r['fair'])
        assert sum(law.values())==1
    print(deck,len(grouped),seen,'joint and fair probabilities matched')
check('/tmp/f3c3-reproduced','RRRRRRBBBBBB')
check('/tmp/f3c3-counter','RRRBRB')
```
