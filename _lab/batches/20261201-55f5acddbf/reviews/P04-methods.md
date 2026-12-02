# P04 · SeatForge implementation and methods review

Reviewer /root/methods, independent of the owner and the other two research reviewers. Project code and tests were read from a private `git archive` of commit `f843ec1e91d215313b5f676cd75ed59bdec72b54`, project tree `357aef0a02748690788d7b11dff9539686da3cab`. CPython 3.12.14 on Linux x86_64. No changes to implementation, package tests or experimental evidence.

## Methods and findings

I compared the Boston implementation to a separate synchronous-round simulator that allocates by each school's own public priority list. I evaluated DA by enumerating the Cartesian product of every student's listed seats plus the outside option, rejecting capacity excesses, then testing whether enough higher-priority incumbents precede each potential blocking applicant. An independently generated 240-market sample included two to five students, one to four schools, zero to three seats, empty and truncated lists, and distinct strict school priorities. Each DA allocation was feasible and weakly preferred by every student to every enumerated stable alternative. All explicit blocking pairs and 476 Boston adjacent-report opportunities agreed with the independent check. There were 241 distinct stable assignments across the sample, so the optimality check included a market with alternatives.

The accepted/reconsidered proposals match the distinction between Boston and student-proposing responsive DA in the design's Gale–Shapley and Abdulkadiroğlu–Sönmez references. True preference ordering scores each unilateral misreport. Capacity, priorities, seed and all other students' lists are held fixed inside that comparison. Moving the popular school ahead before truncation can change the acceptable set across paired conditions; the README discloses this. I recomputed both reported effects and 95% intervals directly from the per-market opportunity counts. The paired means are 0.04138959867 and 0.09456290336, below 0.10 in the specified primary condition. The percentile limits use sorted bootstrap values 250 and 9750 (one-indexed) out of 10,000. The panel's unit of comparison and its reported denominators do not conflate reports and applicants.

The documented consumer command `python -B seatforge.py examples/crossing.json` reproduced `evidence/witness.json` byte-for-byte. The package suite also checked malformed inputs, multi-seat/zero-capacity allocations and the stored aggregate study.

**V1 verdict.** No algorithm or metric defect observed in these checks. Adjacent exchanges at truthful profiles are a restricted class of unilateral reports. The finite data cannot be interpreted as behavior under incomplete information, a strategic equilibrium or population-wide school preferences. The planned best-response follow-up needs separate method validation.

## Independent inputs, commands and observed outputs

Run from the extracted `seat-forge--55f5--p04` directory. Save the following independent checker outside the project as `../check04.py`.

```sh
PYTHONPATH=. python -B ../check04.py
python -B -m unittest discover -s tests -v
```

<details><summary>Checker source</summary>

```python
from seatforge import parse_market,boston,deferred,describe
from itertools import product
from collections import Counter
import random, statistics, json
from pathlib import Path
r=random.Random(15907)
total=Counter()
for j in range(240):
 st=['p'+str(i) for i in range(r.randrange(2,6))]
 sc=['s'+str(i) for i in range(r.randrange(1,5))]
 prefs={i:r.sample(sc,r.randrange(len(sc)+1)) for i in st}
 caps={s:r.randrange(4) for s in sc}
 prio={s:r.sample(st,len(st)) for s in sc}
 m=parse_market({'students':prefs,'capacities':caps,'priorities':prio})
 def rank(i,s):
  return (prefs[i]+[None]).index(s)
 def blocks(seats):
  bs=set()
  for i,own in zip(st,seats):
   for s in prefs[i][:rank(i,own)]:
    better=sum(o==s and prio[s].index(k)<prio[s].index(i) for k,o in zip(st,seats))
    if better<caps[s]: bs.add((i,s))
  return bs
 def iamatch(pp):
  assigned=dict.fromkeys(st)
  for t in range(len(sc)):
   for s in sc:
    left=caps[s]-list(assigned.values()).count(s)
    demand=[i for i in prio[s] if assigned[i] is None and pp[i][t:t+1]==[s]]
    for i in demand[:left]: assigned[i]=s
  return [assigned[i] for i in st]
 stable=[]
 for seats in product(*(prefs[i]+[None] for i in st)):
  if any(seats.count(s)>caps[s] for s in sc): continue
  if not blocks(seats): stable.append(seats)
 for rule in (boston,deferred):
  o=describe(m,rule)
  observed=[o['assignment'][i] for i in st]
  assert set(map(tuple,o['blocking_pairs']))==blocks(observed)
  if rule is deferred:
   assert tuple(observed) in stable
   assert all(rank(i,observed[k])<=rank(i,s[k]) for k,i in enumerate(st) for s in stable)
   assert not o['adjacent']['gains']
  else:
   assert observed==iamatch(prefs)
   expected=[]
   for k,i in enumerate(st):
    for t in range(len(prefs[i])-1):
     pp=prefs.copy(); a=pp[i]=prefs[i].copy(); a[t],a[t+1]=a[t+1],a[t];
     alt=iamatch(pp)[k]
     if rank(i,alt)<rank(i,observed[k]): expected.append((i,t+1,alt))
     total['tested_adjacent']+=1
   assert expected==[(v['student'],v['swap_positions'][0],v['received']) for v in o['adjacent']['gains']]
  total['assignments']+=1
 total['markets']+=1
 total['stable_allocations']+=len(stable)
print(dict(total))
panel=[json.loads(l) for l in Path('evidence/panel.jsonl').read_text().splitlines()]
for cap in (4,3):
 d={}
 for row in panel:
  if row['seats_each']!=cap: continue
  adj=row['reports']['boston']['adjacent']
  d[row['seed'],row['demand']]=adj['profitable_students']/adj['eligible_students']
 vals=[d[s,'concentrated']-d[s,'diffuse'] for s in range(1,31)]
 boot=random.Random(811); sr=sorted(statistics.mean(boot.choices(vals,k=30)) for _ in range(10000))
 print('capacity',cap,'mean',statistics.mean(vals),'percentile 95% nearest rank',sr[249],sr[9749],'signs',sum(v>0 for v in vals),vals.count(0),sum(v<0 for v in vals))
```

</details>

```text
{'tested_adjacent': 476, 'assignments': 480, 'markets': 240, 'stable_allocations': 241}
capacity 4 mean 0.04138959867052477 percentile 95% nearest rank 0.013911859267896417 0.06799487189647373 signs 18 9 3
capacity 3 mean 0.09456290335749212 percentile 95% nearest rank 0.06368227040255577 0.1271780270252474 signs 23 4 3
test_empty_lists_zero_capacity_and_multiseat (test_seatforge.UserWorkflow.test_empty_lists_zero_capacity_and_multiseat) ... ok
test_malformed_market_is_rejected (test_seatforge.UserWorkflow.test_malformed_market_is_rejected) ... ok
test_truthful_assignment_and_strategic_score (test_seatforge.UserWorkflow.test_truthful_assignment_and_strategic_score) ... ok
test_enumerated_oracle_matches_hand_calculation (test_study.StudyControls.test_enumerated_oracle_matches_hand_calculation) ... ok
test_label_changes_preserve_assignments (test_study.StudyControls.test_label_changes_preserve_assignments) ... ok
test_pairing_and_capacity_treatment (test_study.StudyControls.test_pairing_and_capacity_treatment) ... ok
test_zero_student_market (test_study.StudyControls.test_zero_student_market) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.271s

OK
```

## Independent V3 methods retest · 2026-12-02

Reviewed commit `cd9dd1654660596c57aee716a8af43d109f03aa3`, project tree `87689c10646505e2f34a25d7e0b5508d65dab52c`. Original independent methods reviewer, CPython 3.12.14, Linux x86_64. Extracted a clean archive, reran the V1 checker above and executed `python -B -m unittest discover -s tests -v`.

**Disposition: pass.** The V1 review had no open method defects. Repeating the original 240-market DA and IA comparison recovered its 480 correct assignments, 476 perturbations and both paired effect estimates. The new frontier criterion follows from first-round irrevocability: placing the target first secures a seat exactly when fewer than its capacity of other first-choice applicants outrank the focal student. An empty report witnesses the outside option. The best acceptable choice and explicit witness are scored in the original preferences.

As an independent V3 check I drew 80 additional markets with one to five students, one to four schools, capacities 0–3, independent strict priorities, and potentially empty lists. An independently coded simulator ran every ordered subset of all schools for each focal applicant. All 251 student profiles, 4,749 reports and the 209 attainable school memberships outside the original lists agreed with the cutoff. Each claimed best choice was realized by its witness in both this simulator and the public replay function. `python -B frontier_study.py --out ../frontier` regenerated both compressed raw result streams and the aggregate JSON byte-for-byte. These results concern unilateral access with fixed other reports and full market information.

Observed output:

```text
{'tested_adjacent': 476, 'assignments': 480, 'markets': 240, 'stable_allocations': 241}
capacity 4 mean 0.04138959867052477 percentile 95% nearest rank 0.013911859267896417 0.06799487189647373 signs 18 9 3
capacity 3 mean 0.09456290335749212 percentile 95% nearest rank 0.06368227040255577 0.1271780270252474 signs 23 4 3
new markets 80 student profiles 251 all partial reports 4749 attainable initially unlisted memberships 209
----------------------------------------------------------------------
Ran 11 tests in 1.374s

OK
```

<details><summary>Additional reproducible checks</summary>

The complete additional independent checker follows. Run in the pinned project with `PYTHONPATH=. python -B ../extra04.py`.

```python
from seatforge import parse_market,frontier,replay
from itertools import permutations
import random
r=random.Random(417713)
trials=reports=profiles=unlisted=0
for j in range(80):
 st=list('ABCDE')[:r.randrange(1,6)]
 sc=list('WXYZ')[:r.randrange(1,5)]
 pp={i:r.sample(sc,r.randrange(len(sc)+1)) for i in st}
 prior={s:r.sample(st,len(st)) for s in sc}; q={s:r.randrange(4) for s in sc}
 m=parse_market(dict(students=pp,capacities=q,priorities=prior))
 front=frontier(m)
 def sim(p):
  closed=dict.fromkeys(st); rem=q.copy()
  for k in range(len(sc)):
   for s in sc:
    win=[i for i in prior[s] if closed[i] is None and p[i][k:k+1]==[s]][:rem[s]]
    for i in win: closed[i]=s
    rem[s]-=len(win)
  return closed
 base=sim(pp)
 for student in st:
  seen=set()
  for k in range(len(sc)+1):
   for perm in permutations(sc,k):
    p=dict(pp); p[student]=list(perm); seen.add(sim(p)[student]); reports+=1
  f=front['students'][student]
  assert seen==set(f['attainable_schools'])|{None}
  unlisted+=len(seen-set(pp[student])-{None})
  best=next((s for s in pp[student] if s in seen),None)
  p=dict(pp); p[student]=f['witness_report']
  assert f['best_acceptable']==sim(p)[student]==best
  out=replay(m,student,f['witness_report'])['boston']
  assert out['replayed_assignment']==best and out['truthful_assignment']==base[student]
  profiles+=1
 trials+=1
print('new markets',trials,'student profiles',profiles,'all partial reports',reports,'attainable initially unlisted memberships',unlisted)
```

</details>
