# Rain Interval — independent final scientific review

**Verdict: PASS within the scope below.** Project `20261201-b50fa832-P07`. Reviewer task `/root/science_release`. Frozen V3 source commit `5063aac6d34e4b4a91d3e99518f662636e14ad9d`. I reviewed the initial [method](method.md), [reproduction](reproduction.md) and [sources](sources.md) reports, and ran the checks below against `/workspace/scratch/review/5063aac6d34e4b4a91d3e99518f662636e14ad9d/rain-interval--b50fa832--p07` using CPython 3.12.14.

The eight-test suite passed. The independent run reproduced the five generated study tables byte for byte. All 21,084 bin comparisons across 864 runs and 16 distinct storms contained the truth under the specified model. The understated cap was rejected. A rounded timestamp and a missing tip each produced an undetected coverage failure in the stress cases.

**Closed, low (S07-1).** For the final ten seconds ending at a 120-second tip with 0.2 mm bucket and 6 mm/h cap, the bounds were both 1/60 mm. The terminal count was 1/5 mm. The ratio was 12 and the CLI reporting function returned `no` for closure membership. The README explains the units, right endpoint convention and potential violation. The method and reproduction reviews reported no outstanding findings.

**V3 attainability.** I independently enumerated constant unit-cell rates 0, 1, 2 at three bucket sizes over successive 3- and 4-second intervals. For every one of the 84 targets I compared relaxed endpoints and existence of a strictly positive final cell in each tip interval. Agreement held for all four combinations of attainable endpoints (39 both, 24 low only, 13 high only, 8 neither). I integrated 336 emitted histories at two mixing weights and verified exact tip times, terminal volumes, rate caps and attained or mixed target depths. The bounds apply marginally for a single target with exact, complete ideal-gauge records and an externally valid cap.

## Reproduction commands

From the named source directory, set `out` to an empty writable scratch directory. The generation commands and comparisons below all exited zero.

```sh
python -B -m unittest -q
cp experiment.py rain.py "$out/"
python -B "$out/experiment.py"
for table in runs storm-truth paired stress regimes; do
    cmp "results/$table.csv" "$out/results/$table.csv" || exit 1
done
```

## Independent probe

Save the following as `/tmp/p07-release-probe.py` and run `PYTHONPATH=. python -B /tmp/p07-release-probe.py` in the same source directory. The probe exited zero. Its assertions and inputs specify the additional acceptance checks.

```python
from fractions import Fraction as F
from itertools import product, combinations
from collections import Counter
from rain import Gauge,reported_bounds
flags=Counter(); checks=0
for q in (1,3,6):
    g=Gauge(tuple(map(F,(0,3,7))),F(q),F(2))
    intervals=[[s for s in product(range(3),repeat=d) if sum(s)==q] for d in (3,4)]
    combos=[(u+v,u[-1]>0 and v[-1]>0) for u,v in product(*intervals)]
    for a,b in combinations(range(8),2):
        relaxed=[sum(s[a:b]) for s,_ in combos]
        strict={sum(s[a:b]) for s,ok in combos if ok}
        edges=min(relaxed),max(relaxed); attained=tuple(v in strict for v in edges)
        assert g.bounds(a,b)[:2]==edges and g.attainability(a,b)==attained
        flags[attained]+=1
        for mix in (F(1,17),F(1,1009)):
            rows=list(g.witness(a,b,mix,True))
            for name,edge,ok in zip(('low','high'),edges,attained):
                mass=target=F(); tips=[]
                for _,x,y,rate,depth in [r for r in rows if r[0]==name]:
                    assert 0<=rate<=7200 and (y-x)*rate/3600==depth
                    assert mass+depth<=q
                    if mass+depth==q:
                        assert rate>0
                        tips.append(y); mass=0
                    else: mass+=depth
                    if a<=x<y<=b: target+=depth
                assert tips==[3,7] and mass==0
                assert target==(edge if ok else (1-mix)*edge+mix*g.bounds(a,b)[3])
                checks+=1
print("84 targets; empirical attainment classes",dict(flags),";",checks,"full histories replayed")
g=Gauge((F(0),F(120)),F(1,5),F(6,3600))
row=list(reported_bounds(g,F(10),F(0)))[-1]
assert row[4:6]==(F(1,60),F(1,60)) and row[8]==F(1,5) and row[-1]=='no'
print("terminal / maximum",row[8]/row[5],"; final flag",row[-1])
```
