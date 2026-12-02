# The Last Seat — question and literature review

Independent reviewer `/root/r_sources` for project `20261201-b50fa832-P08`. Inspected 2026-12-01, 18:19–18:21 UTC. V1 code commit `cba65ac43a2da7574ae5ab631258e328ac1474a6`. I ran the commands below in a temporary snapshot copy on Linux x86_64 with CPython 3.12.14.

**Decision — pass the research conclusions within the stated intervention model.** The boundary shortcut has concrete counterexamples. The all-direct minimum agrees with the small-case oracle in every reported case. The three-comparison algorithm also has a frontier argument for its broader input domain. One minor complexity statement needs correction.

| Item | Verdict and evidence |
|---|---|
| Allocation and source data | Pass. The Census Bureau defines successive equal-proportions priorities by the geometric mean. Table 1 gives Minnesota 5,709,752 and eight seats, New York 20,215,751 and 26 seats, and the 50-state total 331,108,434. The published priority PDF puts Minnesota's eighth, New York's 27th and Ohio's 16th at ranks 435, 436 and 437. The released row-order tie rule is an explicit convention for hypothetical inputs. [Bureau procedure](https://www.census.gov/newsroom/blogs/random-samplings/2021/04/how-apportionment-is-calculated.html) · [2020 tables](https://www.census.gov/data/tables/2020/dec/2020-apportionment-data.html) · [Table 1](https://www2.census.gov/programs-surveys/decennial/2020/data/apportionment/apportionment-2020-table01.pdf) · [Priority list, p. 8](https://www2.census.gov/programs-surveys/decennial/2020/data/apportionment/2020PriorityValues.pdf) |
| Distinct interventions and contribution | Pass. The Bureau already reported the 89-person New York addition while holding all other populations constant. Counting a conserving transfer changes both priorities. The independent integer arithmetic below reproduces both flips. The added contribution comprises route comparisons, lower-bound certification and counterexamples. These mathematical margins quantify sensitivity of this input table and say nothing about the likelihood of a miscount. [April 26, 2021 news-conference transcript, p. 16](https://www.census.gov/content/dam/Census/newsroom/press-kits/2021/apportionment-news-conference-transcript.pdf#page=16) |
| Hypothesis, falsifier, baseline | Pass. One disagreement refutes exact agreement with the small-case oracle. A finite overestimate on distinct boundary states suffices to refute the shortcut. In an independent check on all 25,023 triples/house combinations with a distinct boundary pair, 454 overestimates remain even if that physical route is tested for any change by reapportioning at each possible amount. Same-state boundary cases are excluded from that denominator. |
| Theory and scope | Pass. For a fixed old seat vector only its awarded-last and excluded-next frontier matters. Along a transfer D→R, the only possible worsening comes from a declining D incumbent, a rising R challenger, or both. On the equal-population case below B has no competitive award to lose, yet giving C one person makes C take A's seat. A direct crossover test on that physical route therefore misses a real seat transfer. The paper correctly limits the cross-route *direct* minimum's absolute agreement claim to its tested domain. |

**S08-1 · low · open at V1 · owner P08.** The complexity paragraph says file exports are quadratic in the state count. The route CSV contains s(s−1) rows, while the ledger CSV contains H−s award rows; H is a free input. With three states fixed and H increasing from 8 to 80, the route file stays at six data rows and the ledger grows from five to 77. Amend the sentence to distinguish the two outputs. The results and certificates are unaffected.

## Reviewer probes

`python -B -m unittest -q` passed all 12 tests. For the real example the test compares squared-priority integer cross-products. A positive difference means New York's excluded seat wins. The input values in this test were taken directly from Census Table 1. The same script independently scans the archived small-case findings and constructs the three-state witness.

```sh
python -B - <<'PY'
import csv,gzip
from itertools import product
from lastseat import Frontier, allocate, moved
for t in (19,20):
    # Compare New York's 27th with Minnesota's 8th using Table 1 counts.
    print("transfer",t,(20215751+t)**2*56-(5709752-t)**2*702)
for t in (88,89):
    print("addition",t,(20215751+t)**2*56-5709752**2*702)
found=False
for p in product(range(2,10),repeat=3):
    for h in range(4,10):
        f=Frontier(p,h)
        for d,r,t,direct in f.routes():
            if t is not None and direct is None and f.seats[d]==1:
                print("third state",p,h,f.seats,d,r,t,direct,allocate(moved(p,d,r,t),h))
                found=True
                break
        if found: break
    if found: break
with gzip.open("evidence/cases.csv.gz","rt") as f:
    a=list(csv.DictReader(f))
print("oracle rows and mismatches",len(a),sum(r["exact"]!=r["oracle"] for r in a),sum(r["direct"]!=r["oracle"] for r in a))
PY
```

```text
transfer 19 -5778962478
transfer 20 4501668248
addition 88 -1864316232
addition 89 399857792
third state (2, 2, 2) 4 (2, 1, 1) 1 2 1 None (1, 1, 2)
oracle rows and mismatches 29898 0 0
```

The alternative comparison below permits any state to change on the adjacent physical route; it does a full reallocation at each eligible integer along that route. The zero-indexed witness with populations (2,4,4) has a genuine distinct-route overestimate.

```sh
python -B - <<'PY'
from itertools import product
from collections import Counter
from lastseat import Frontier,allocate,moved
counts=Counter()
examples={}
for pop in product(range(2,19),repeat=3):
    for house in range(4,10):
        f=Frontier(pop,house)
        d,r=f.weakest[0],f.strongest[0]
        if d==r:
            continue
        routes=list(f.routes())
        radius=min(t for _,_,t,_ in routes if t is not None)
        any_t=next((t for t in range(1,pop[d]) if allocate(moved(pop,d,r,t),house)!=f.seats),None)
        direct=next(t for i,j,_,t in routes if (i,j)==(d,r))
        kind=('direct higher' if direct!=radius else 'direct exact','route higher' if any_t!=radius else 'route exact')
        counts[kind]+=1
        examples.setdefault(kind,(pop,house,f.seats,d,r,radius,any_t,direct))
print(counts)
for k,v in examples.items():print(k,v)
PY
```

```text
Counter({('direct exact', 'route exact'): 24569, ('direct higher', 'route higher'): 454})
('direct exact', 'route exact') ((2, 2, 2), 4, (2, 1, 1), 0, 1, 1, 1, 1)
('direct higher', 'route higher') ((2, 4, 4), 5, (1, 2, 2), 2, 1, 1, 2, 2)
```

```sh
for h in 8 80; do
    python -B lastseat.py data/strict-counterexample.csv --house "$h" --ledger "/tmp/r-sources/ledger-$h.csv" --pairs "/tmp/r-sources/pairs-$h.csv" > "/tmp/r-sources/audit-$h.json"
    wc -l "/tmp/r-sources/ledger-$h.csv" "/tmp/r-sources/pairs-$h.csv"
done
```

```text
  6 /tmp/r-sources/ledger-8.csv
  7 /tmp/r-sources/pairs-8.csv
 78 /tmp/r-sources/ledger-80.csv
  7 /tmp/r-sources/pairs-80.csv
```

Hashes from `sha256sum lastseat.py data/census2020.csv data/published_priorities.csv evidence/cases.csv.gz PREREGISTRATION.md`:

```text
808f672b649aaf2a3f34429431e6e22700e5753fca6f0ce29ce1479411d05628  lastseat.py
214aaae38bd2d6b7571da6517c9d3992e56e5a0954491ce063ea658a10d58d20  data/census2020.csv
614a237707487a78cdbf4ab231a3a376246bfa20743ff46d66f3dbbb8c3278e3  data/published_priorities.csv
b0cb348cfca1b55e2647ce922a258288a0cded30e96af6360a1f42212e8f50de  evidence/cases.csv.gz
eb98d7f3f281d15909b1cb1f9d8c572842df1abe361f84dbeddccf263c0b8581  PREREGISTRATION.md
```

