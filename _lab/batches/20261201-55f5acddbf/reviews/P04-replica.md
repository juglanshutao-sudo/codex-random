# P04 SeatForge · independent reproduction and counterexamples

Reviewer /root/replica independently inspected an isolated git archive of V1 commit `f843ec1e91d215313b5f676cd75ed59bdec72b54`, project tree `357aef0a02748690788d7b11dff9539686da3cab`. The reviewer did not author or alter the project, corpus, tests or preregistration. Runtime was CPython 3.12.14, Linux 6.18.64 x86_64. Commands below run from the archived project directory.

## Reproduction and consumer entry point

`python -B study.py --out /tmp/repl55/frozen04` and `cmp` versus all three archived outputs matched byte-for-byte. SHA-256 of exhaustive.jsonl.gz was 178fb077083e624e2dbecc142a16b69b6c5807172a89d2453c9c5910f58ca705, panel.jsonl was df7f95f07a7965d4d8cae16ca2a213a222314bdf2f044f01e2fb0e79b0bae6d7, and summary.json was 005b7e6630595f6dbd05a57e6965d7c2e857320363389aa40b7e03e2ccd07eb1. `python -B seatforge.py examples/crossing.json` matched evidence/witness.json; `python -B -m unittest discover -s tests -v` passed 7/7. The generator's study, preregistration and README agree on a failed primary threshold of 0.10, mean 0.04138959867, interval [0.01391185927, 0.06799487190], sign counts 18/9/3. All 4,500 exhaustive markets ran, with 432 unstable Boston markets, 576 Boston gain markets, and zero DA instability or gain markets.

## Independent broader-market comparison

Using seed 417711, I generated 400 new four-student/three-school markets with strict lists of length 0–3 and seats 0–2. The independent Boston evaluator sorts all ranked applicant-school edges by application rank and then school priority and consumes them greedily. My DA reference enumerates every acceptable feasible assignment, filters by the vacancy/lower-priority blocking definition and checks student optimality against every stable assignment. I also enumerated every permutation on each student's own list with others truthful. This checks different capacities, a different market size and a wider deviation class than the 3-by-2 exhaustive corpus.

Across 405 stable assignments retained by the independent oracle, all DA assignments and optimality comparisons passed. All Boston truthful, blocking-pair and adjacent-gain reports matched, all 4,150 DA unilateral permutation evaluations (including truth) failed to improve true rank. Boston gave 69 student-market observations a profitable adjacent swap versus 79 with any order of the same list. This establishes a concrete strict lower-bound witness for the adjacent-only diagnostic. In seed-stream market 59 (zero-based), numbered schools have capacities (1,0,0), student lists ((1,0),(2,1,0),(),(0,1)), and priorities at schools 0/1/2 are ((0,1,3,2),(1,0,3,2),(2,3,0,1)). Truthful Boston awards school 0 to student 3. Student 1 has no profitable adjacent swap, yet receives school 0 when it moves from third to first. The school numbers are identifiers and zero is a legitimate school.

**Verdict.** The finite-market results and failed H1 are reproducible. No V1 correctness discrepancy was found. The manipulation diagnostic is explicitly limited to adjacent swaps with others truthful; neither a general strategic equilibrium nor actual application behavior was tested. The witness is ready for any future best-response extension, as separate evidence.

## Independent probe source

Save this listing as `probe.py` outside the project and run `PYTHONPATH=. python -B /path/to/probe.py` from the archived directory.

```python
import itertools,random
from collections import Counter
from seatforge import parse_market,describe,boston,deferred
R=random.Random(417711)
tot=Counter()
first=None
def greedy(p,pri,cap):
    edges=sorted((k,s,pri[s].index(i),i) for i,row in enumerate(p) for k,s in enumerate(row))
    result=[None]*len(p)
    for _,s,_,i in edges:
        if result[i] is None and result.count(s)<cap[s]: result[i]=s
    return tuple(result)
def score(row,x): return len(row) if x is None else row.index(x)
def blocks(p,pri,cap,out):
    return {(i,s) for i,row in enumerate(p) for s in row[:score(row,out[i])]
            if sum(x==s for x in out)<cap[s] or any(out[j]==s and pri[s].index(j)>pri[s].index(i) for j in range(len(p)))}
for ii in range(400):
    p=[R.sample(range(3),R.randrange(4)) for _ in range(4)]
    pri=[R.sample(range(4),4) for _ in range(3)]
    cap=[R.randrange(3) for _ in pri]
    market=parse_market({'students':{str(i):[str(x) for x in row] for i,row in enumerate(p)},
        'capacities':{str(s):x for s,x in enumerate(cap)},
        'priorities':{str(s):list(map(str,order)) for s,order in enumerate(pri)}})
    a=greedy(p,pri,cap)
    opts=itertools.product(*(row+[None] for row in p))
    stable=[out for out in opts if all(out.count(s)<=q for s,q in enumerate(cap)) and not blocks(p,pri,cap,out)]
    d=deferred(market,market.prefs)
    assert d in stable and all(score(p[i],d[i])<=score(p[i],o[i]) for o in stable for i in range(4))
    assert a==boston(market,market.prefs)
    report=describe(market,boston); da=describe(market,deferred)
    assert report['blocking_pairs']==[[str(i),str(s)] for i,row in enumerate(p) for s in row if (i,s) in blocks(p,pri,cap,a)]
    assert not da['blocking_pairs'] and da['adjacent']['profitable_students']==0
    winners=[]; full=[]; ng=0
    for i,choices in enumerate(p):
        local=False
        for k in range(len(choices)-1):
            rr=choices[:];rr[k:k+2]=reversed(rr[k:k+2]);y=p[:];y[i]=rr
            better=score(choices,greedy(y,pri,cap)[i])<score(choices,a[i]);local|=better;ng+=better
        if local:winners.append(i)
        success=False
        for rr in itertools.permutations(choices):
            y=p[:];y[i]=rr;out=greedy(y,pri,cap)
            assert score(choices,deferred(market,y)[i])>=score(choices,d[i])
            success |= score(choices,out[i])<score(choices,a[i]);tot['reports_including_truth']+=1
        if success:full.append(i)
        if success and not local and first is None:first=(ii,p,pri,cap,i,a)
    assert (ng,len(winners))==(report['adjacent']['profitable_reports'],report['adjacent']['profitable_students'])
    tot['stable_checked']+=len(stable);tot['adjacent_beneficiaries']+=len(winners);tot['all_permutation_beneficiaries']+=len(full)
print(dict(tot),'first boundary witness',first)
```


## Final retest of report replay and the complete opportunity set

Reviewed from git archive cd9dd1654660596c57aee716a8af43d109f03aa3, project tree 87689c10646505e2f34a25d7e0b5508d65dab52c; CPython 3.12.14. `python -B -m unittest discover -s tests -q` passed 11/11. `python -B seatforge.py examples/missed-adjacent.json --replay 1 '["0","2","1"]'` independently replays the V1 market-59 witness above: Boston true rank improves 4 to 3 despite no beneficial adjacent report, while DA rank stays 4. `python -B frontier_study.py --out OUT` reproduced frontier-summary.json and both compressed raw streams byte-for-byte. Its original small-market checks scanned 67,500 reports, reviewer-stream checks 25,600, and all 2,880 panel best-report certificates replayed. At balanced capacity the change from adjacent to full beneficiaries was 42→52 diffuse versus 68→69 concentrated; scarcity yielded 105→141 and 162→164.

Independent new-market test (below) used 64 five-student/four-school markets, capacity 0–3, seed 7193, and separately sorted Boston application edges. Enumerated every ordered partial report, including the empty list and formerly unacceptable schools. Across 320 student-market observations and 20,800 deviation reports, attainable school sets and best outcomes subject to the true list matched in every case. Outside was always attainable. **Final independent verdict: pass for fixed others' truthful reports and the stated strict priority model.**

Additional independently written probe, run using the PYTHONPATH command above.

```python
import itertools,random
from seatforge import parse_market,frontier
rng=random.Random(7193)
def greedy(p,pri,cap):
    edges=sorted((k,s,pri[s].index(i),i) for i,row in enumerate(p) for k,s in enumerate(row))
    result=[None]*len(p)
    for _,s,_,i in edges:
        if result[i] is None and result.count(s)<cap[s]: result[i]=s
    return result
reports=[u for k in range(5) for u in itertools.permutations(range(4),k)]
n=0
for _ in range(64):
    p=[rng.sample(range(4),rng.randrange(5)) for i in range(5)]
    pri=[rng.sample(range(5),5) for j in range(4)]
    cap=[rng.randrange(4) for j in range(4)]
    data={'students':{str(i):list(map(str,x)) for i,x in enumerate(p)},'capacities':{str(i):x for i,x in enumerate(cap)},'priorities':{str(i):list(map(str,x)) for i,x in enumerate(pri)}}
    res=frontier(parse_market(data))
    for i,order in enumerate(p):
        row=res['students'][str(i)]
        outcomes=set()
        for rr in reports:
            actual=p[:];actual[i]=rr;outcomes.add(greedy(actual,pri,cap)[i]);n+=1
        assert None in outcomes
        assert {str(a) for a in outcomes if a is not None}==set(row['attainable_schools'])
        best=next((s for s in order if s in outcomes),None)
        assert (None if best is None else str(best))==row['best_acceptable']
print('new markets',64,'students',320,'reports',n,'failures',0)
```
