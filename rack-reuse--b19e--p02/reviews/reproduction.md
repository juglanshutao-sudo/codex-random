# Independent reproduction review

Reviewer task `/root/reproduce` · 2026-12-01 UTC · project P02 · frozen commit `8a5c5533d2f8d3689f9cae7dd06a2fc24e2c7201`

**V1 verdict.** The five-seed experiment and event replay reproduce, and an independent eviction implementation agrees with the archived counters. Oversize bypass creates a concrete exception to a monotonic-capacity interpretation.

## Frozen reproduction

I extracted the named project directly from its frozen Git tree to a scratch directory. Environment: Linux, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8. No project implementation was modified during these checks.

```sh
cd /workspace/codex-random
mkdir -p /tmp/repro-b19e-p02
git archive 8a5c5533d2f8d3689f9cae7dd06a2fc24e2c7201 rack-reuse--b19e--p02 | tar -x -C /tmp/repro-b19e-p02
cd /tmp/repro-b19e-p02/rack-reuse--b19e--p02
export MPLCONFIGDIR=/tmp/mpl-repro-b19e OPENBLAS_NUM_THREADS=1
python3 rack.py study review-output && cmp review-output/runs.csv evidence/v1/runs.csv && cmp review-output/summary.csv evidence/v1/summary.csv && cmp review-output/paired.csv evidence/v1/paired.csv && python3 -m unittest -v
```

The three study CSVs matched byte for byte, covering 135 policy runs, 45 paired comparisons and nine summary rows. The five unit tests passed. At 65,536 bytes the mean byte-hit differences in percentage points were +6.02929656 (small-hot), −3.35703529 (shuffled) and −3.89694074 (large-hot).

## Independent event accounting

The reviewer’s residual-credit model uses integer arithmetic on the registered object sizes, updates credits on eviction, and represents recency by insertion order. It consumes the project’s generated workload to isolate policy accounting. Four counters for each of 135 runs matched.

```sh
python3 - <<'PY'
import csv,random
from pathlib import Path
from rack import generated
raw=list(csv.DictReader(open('review-output/runs.csv')))
checked=0
for row in raw:
    cap=int(row['capacity'])
    pol=row['policy']
    trace=generated(int(row['seed']),row['layout'])
    residents={}  # insertion order records last update; credits are remaining amounts
    used=0
    hits=byte_hits=evictions=bypasses=0
    for index,(key,size) in enumerate(trace):
        score=index>=1000
        victims=0
        if key in residents:
            del residents[key]
            hits+=score; byte_hits+=size*score
        elif size>cap:
            bypasses+=score; continue
        else:
            while used+size>cap:
                if pol=='lru':
                    victim=next(iter(residents))
                else:
                    low=min(v[1] for v in residents.values())
                    for v in residents.values(): v[1]-=low
                    victim=next(k for k,v in residents.items() if not v[1])
                used-=residents.pop(victim)[0]
                evictions+=score
            used+=size
        residents[key]=[size,8192//size if pol=='gd-unit' else 1]
    assert [hits,byte_hits,evictions,bypasses]==[int(row[k]) for k in ['hits','hit_bytes','evictions','bypasses']]
    checked+=1
print('independent integer-credit replay agreed on four counters for',checked,'policy runs')
PY
```

### Boundary on capacity comparisons

Exhaustive enumeration found `aca` as a three-request witness, with `a` of size one byte and `c` of size three. LRU records one hit byte at capacity 2 and zero at capacity 3. The smaller cache bypasses `c`; admitting it in the larger cache evicts `a`. The two final `cmp` commands below also reproduced the archived four-request event log and JSON replay exactly. The registered smallest capacity exceeds the largest object. This witness concerns the public replay model and cannot overturn the three registered layout means.

```sh
python3 - <<'PY'
from itertools import product
from rack import simulate
sizes = {'a':1,'b':2,'c':3}
for n in range(2,9):
 hits = []
 for seq in product(sizes,repeat=n):
  trace = [(k,sizes[k]) for k in seq]
  a,b=(simulate(trace,cap)['lru']['hit_bytes'] for cap in (2,3))
  if a>b:
   print(''.join(seq),'capacity 2:',a,'capacity 3:',b)
   raise SystemExit
PY
python3 rack.py replay examples/large-reuse.csv --capacity 3 --events replay-log.jsonl > replay.json && cmp replay-log.jsonl evidence/v1/large-events.jsonl && cmp replay.json evidence/v1/large-replay.json
```
