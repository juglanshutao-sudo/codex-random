# Shard Census · independent final retest

Reviewer `/root/p12` independently retested frozen commit `70b51edc3b5d1c66cb709cdee38b5f367f6d86de` from tracked files extracted with `git archive`. Environment used CPython 3.12.14 on Linux 6.18.64 x86_64, with SciPy 1.17.0 and Matplotlib 3.10.8 available.

**Pass.** `lab.summarize` rejects the reported 12-row subset, a missing row, an appended duplicate and a count-preserving duplicate substitution. The full sweep contains 288 oracle matches and 32 primary cases, with 84.4231% median payload savings. Short and skewed disjoint inputs independently reproduce zero payload savings. I recomputed five hypothetical request charges from the raw bytes and request counts. At 2,048 bytes per request, 16 of 32 conditions lose and median savings are −4.0888%. The findings apply to the documented synthetic occupancy and costing assumptions.

## Reproduction

Run from the repository root with a fresh temporary directory. All 10 tests passed and every listed file comparison exited 0.

```sh
R=$(mktemp -d)
git archive 70b51edc3b5d1c66cb709cdee38b5f367f6d86de shard-census--af1d--p02 | tar -x -C "$R"
cd "$R/shard-census--af1d--p02"
python -B -m unittest -v
python -B lab.py sweep --csv ../replay02.csv > ../replay02.json
cmp evidence/trials.csv ../replay02.csv
cmp evidence/summary.json ../replay02.json
python -B lab.py compare example.json --k 3 --page 2 --seed 0 --trace > ../example02.json
cmp evidence/example-output.json ../example02.json
```

## Independent probes

From the extracted project, the following probe returned exit 0.

```sh
PYTHONPATH=. python -B - <<'PY'
import csv,json,subprocess,sys
from statistics import median
from lab import experiment,summarize
rows=list(experiment())
for label,subset in [('12-cell subset',[r for r in rows if r['page']==8 and r['seed']==0]),('missing',rows[:-1]),('duplicate',rows+[rows[0]]),('substitution',rows[:-1]+[rows[0]])]:
    try: summarize(subset)
    except ValueError as e: print(label,'rejected',str(e))
    else: raise AssertionError(label)
for label,groups in [('short',[[s] for s in range(8)]),('skew',[list(range(256))]+[[] for _ in range(7)])]:
    path='../boundary02.json'
    open(path,'w').write(json.dumps(groups))
    d=json.loads(subprocess.check_output([sys.executable,'-B','lab.py','compare',path,'--k','64','--page','8','--trace']))
    assert sum(p['count'] for p in d['page_trace'])*8==d['paged_bytes'] and d['oracle_match']
    print(label,*(d[k] for k in ('truth','eager_bytes','paged_bytes','eager_requests','paged_requests')))
raw=[r for r in csv.DictReader(open('evidence/trials.csv')) if r['page']=='8' and r['shards'] in ('8','32') and r['common_percent'] in ('0','50')]
for expected in json.load(open('evidence/summary.json'))['primary_request_cost_sensitivity']:
    b=expected['bytes_per_request']
    def cost(r,method): return int(r[method+'_bytes'])+b*int(r[method+'_requests'])
    savings=[1-cost(r,'paged')/cost(r,'eager') for r in raw]
    assert len(savings)==32 and abs(median(savings)-expected['median_saved'])<1e-12 and sum(x<0 for x in savings)==expected['losing_conditions']
    print(b,round(median(savings),6),sum(x<0 for x in savings))
PY
```

Observed output

```text
12-cell subset rejected registered grid needs each of the 288 conditions exactly once
missing rejected registered grid needs each of the 288 conditions exactly once
duplicate rejected registered grid needs each of the 288 conditions exactly once
substitution rejected registered grid needs each of the 288 conditions exactly once
short 8 64 64 8 8
skew 256 520 520 8 16
0 0.844231 0
100 0.665222 0
512 0.293605 8
1024 0.108161 13
2048 -0.040888 16
```
