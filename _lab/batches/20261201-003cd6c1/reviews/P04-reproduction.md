# Changeover · independent reproduction and counterexample

Reviewer `/root/review_reproduce`, batch 20261201-003cd6c1, 2026-12-02 UTC. I verified all 19 project files against their Git blob IDs under `dcd6eac` and ran the isolated copy using CPython 3.12.14 and its standard library.

## Frozen run and summary

```sh
python -B -m unittest -v
python -B changeover.py solve examples/bridge.json --trace > ../demo.json
python -B changeover.py study ../fresh
diff -rq evidence/results ../fresh
```

All five tests passed. All eight results files matched byte-for-byte, including all 144 JSONL path records, 9 family cases and 6 operation-count comparisons. From `paired.csv` I recomputed the per-case fractional repair gaps and their median within each density and scale, obtaining 0.0000%, 9.6478%, 18.6022% (dense) and 0.0000%, 5.6346%, 10.0144% (sparse). Exact and repair each returned A→B→C, value 13, in the three-job bridge; density and weight each returned A→B, value 7. For all 288 archived greedy outputs I tried each omitted job at its chronological position with an independent adjacent-setup predicate. No single job could be inserted. In the bridge example, inserting the omitted C *after the algorithm finishes* is feasible and recovers all 13. One priority pass need not produce an inclusion-maximal chain under nonmetric directed setups.

## Increasing one directed setup can improve both greedy scores

Use four appointments with columns ID, start, finish, value, color:

| ID | Start | Finish | Value | Color |
| --- | ---: | ---: | ---: | ---: |
| H | 0 | 1 | 20 | 0 |
| X | 4 | 6 | 15 | 1 |
| B | 1 | 5 | 14 | 0 |
| C | 5 | 9 | 14 | 0 |

Use a two-color setup matrix with only its 0→1 entry variable; all others are zero. H ranks first in both priority lists. A 0→1 setup of 3 lets H→X fit exactly and then X blocks B and C. Increasing only this setup by 1 causes the same priorities to choose H→B→C and earn 13 additional units of value. Exact and deletion-repair remain at 48 throughout.

| 0→1 setup | Exact | Repair | Density | Weight |
| ---: | ---: | ---: | ---: | ---: |
| 0 | HBC 48 | HBC 48 | HX 35 | HX 35 |
| 3 | HBC 48 | HBC 48 | HX 35 | HX 35 |
| 4 | HBC 48 | HBC 48 | HBC 48 | HBC 48 |

The finite cohort's increasing median repair regret does not imply a monotone heuristic score. This fixture also tests equality at the setup boundary and the orientation of the matrix. Reproduce via the public JSON interface from the project directory with an adjacent scratch directory:

```python
import json, subprocess, tempfile
from pathlib import Path
jobs = [('H',0,1,20,0),('X',4,6,15,1),('B',1,5,14,0),('C',5,9,14,0)]
fields = ('id','start','end','value','color')
with tempfile.TemporaryDirectory() as out:
    p = Path(out)/'case.json'
    for lag in (0,3,4):
        p.write_text(json.dumps({'jobs':[dict(zip(fields,j)) for j in jobs],
                                 'setup':[[0,lag],[0,0]]}))
        res = json.loads(subprocess.check_output(
            ['python','-B','changeover.py','solve',str(p),'--trace']))
        print(lag,[(k,v['path'],v['value']) for k,v in res['schedules'].items()])
```

The registered summary and the exact optimum survive this review. The witness bounds the interpretation of a single pass of either greedy heuristic.
