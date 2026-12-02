# P02 · Shard Census · methods and implementation review

Independent reviewer B, research_method. Examined immutable commit `03cb1ec9b6ac998db540876e9ea6e93ba16fc709`. CPython 3.12.14 on Linux x86_64.

From the repository, the reviewed source can be extracted with `git archive 03cb1ec9b6ac998db540876e9ea6e93ba16fc709 shard-census--af1d--p02 | tar -x -C /tmp/af-method-rev`. The commands below run in the extracted project directory.

## Scientific assessment

The designs share original shard IDs, local sketches, rank function, k and seed. The transfer model charges whole pages and one logical request per response, with the same per-shard initial read as the baseline. The independent oracle uses the global 65th rank to infer how many heads each local shard must expose, then rounds those counts to complete pages including short tails. It does not call either merge implementation. All 288 journal entries reproduce on true cardinality, bytes and requests. The 32 primary pairs supply the registered 84.42% median. Fully overlapping shards independently reproduce the case where requests rise from 8 to 72 at identical payload. Capturing shared inputs across page sizes and excluding unmeasured RPC overhead are appropriate to this design; the three cited interfaces do not constitute deployed network measurements.

## Reproduction

```sh
python -B -m unittest -v
python -B lab.py sweep --csv /tmp/af-method-rev/out02.csv > /tmp/af-method-rev/out02.json && cmp evidence/summary.json /tmp/af-method-rev/out02.json && cmp evidence/trials.csv /tmp/af-method-rev/out02.csv
```

All comparisons exited 0. The unit-test runner concluded:

```text
Ran 9 tests in 0.314s

OK
```

## Finding and disposition

**Requested correction.** `lab.py:summarize` can label a partial factorial grid supported. The reproducer below retains a single seed and one page length and still yields support, with four primary conditions of the registered 32. The archived data contain every key, so the present result stands. Validate expected keys and uniqueness before reporting support and add tests for missing and duplicate cells. Retest the complete grid as well as this subset.

```sh
python -B - <<'PYTEST'
from lab import experiment, summarize
rows=[r for r in experiment() if r['page']==8 and r['seed']==0]
s=summarize(rows)
print('trials',s['trials'],'primary',s['primary_trials'],'supported',s['supported'])
PYTEST
```

Observed output

```text
trials 12 primary 4 supported True
```

## Independent probe

Save this code as `/tmp/af-method-rev/probe02.py`. Run `PYTHONPATH=. python -B /tmp/af-method-rev/probe02.py` from the extracted project directory.

```python
import csv, hashlib, bisect, math, statistics
from collections import defaultdict
from pathlib import Path
rows=list(csv.DictReader(Path('evidence/trials.csv').open()))
assert len(rows)==len({(r['shards'],r['common_percent'],r['seed'],r['page']) for r in rows})==288
savings=[]; full=[]
for row in rows:
    f,p,s,page=map(int,(row['shards'],row['common_percent'],row['seed'],row['page']))
    shared=256*p//100
    groups=[set(range(shared))|set(range(256*(i+1),256*(i+1)+256-shared)) for i in range(f)]
    union=set.union(*groups)
    rank={x:int.from_bytes(hashlib.blake2b(b'i'+str(x).encode(),digest_size=8,key=s.to_bytes(8,'big')).digest(),'big') for x in union}
    limit=sorted(set(rank.values()))[64]
    lists=[sorted({rank[x] for x in g})[:65] for g in groups]
    # Until the first threshold is yielded, every rank below it is consumed.
    # Each nonexhausted list must expose its next head before that final yield.
    counts=[min(len(v),bisect.bisect_left(v,limit)+1) for v in lists]
    words=sum(min(len(v),math.ceil(c/page)*page) for v,c in zip(lists,counts))
    requests=sum(max(1,math.ceil(c/page)) for c in counts)
    assert (len(union),8*words,requests,8*65*f,f)==tuple(map(int,[row[k] for k in ('truth','paged_bytes','paged_requests','eager_bytes','eager_requests')]))
    if page==8 and f in (8,32) and p in (0,50):savings.append(1-words/(65*f))
    if page==8 and f==8 and s==0 and p==100:full.append((8*words,requests))
print('journal rows',len(rows),'primary cells',len(savings),'median saving',statistics.median(savings))
print('complete overlap baseline (4160,8), paged',full[0])
```

Observed output (exit 0):

```text
journal rows 288 primary cells 32 median saving 0.8442307692307692
complete overlap baseline (4160,8), paged (4160, 72)
```
