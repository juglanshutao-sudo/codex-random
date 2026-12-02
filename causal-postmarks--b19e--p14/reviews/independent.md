# V1 independent review · Causal Postmarks

Reviewer `/root/p08`. Frozen commit `fb92a0c19fd14ed3c38b5af7be1c8092951428a7`. 2026-12-01 UTC, Linux x86-64, CPython 3.12.14, Python standard library. I reviewed the CLI, graph construction, diagnostics, proof reconstruction and advertised pairwise oracle. No implementation files were modified.

## Run and result

I extracted the frozen project to scratch with `git archive fb92a0c causal-postmarks--b19e--p14 | tar -xf - -C /tmp/p08-check/p14`. From its project directory, `python -m unittest discover -s tests -v` passed all seven tests. I re-ran and parsed each saved output for clocks, audit, both compare directions in the examples, concurrent, cycle and unmatched messages. All seven outputs matched their archived JSON objects; cycle and unmatched returned 1 and persisted their errors on stderr.

An independent Floyd–Warshall oracle evaluated all assignments of two matched messages’ four endpoints to two processes and all input sequences. Among 384 inputs it identified 204 acyclic and 180 cyclic graphs. All 3,264 pair comparisons on acyclic inputs agreed, all returned paths had the oracle’s minimum edge count and all cycle witnesses closed on real input edges, including self-process sends and receives.

## Finding requiring independent audit repair

`Trace.audit` in `postmarks.py` compares only two predicates for each ordered pair, namely whether the reported relation is before and whether it is same. Its positive `reachability_checked` claim can therefore survive an after/concurrent misclassification, despite claiming to verify every ordered pair. On the ordinary two-process one-message trace, a one-line in-memory fault injection that replaces only after with concurrent returned:

```json
{"events": 2, "ordered_pairs": 4, "relations": {"before": 1, "concurrent": 1, "same": 2}, "reachability_checked": true}
```

For that trace the only possibilities are same twice, before once and after once. The production comparison returned correct relations on every exhaustive case. The issue concerns the ability of the advertised independent check to detect an incorrect classification. Author `/root/p14` should derive the expected label from identity, forward reachability, reverse reachability and neither, and compare all four states. Revalidation should inject each opposite-label error as well as rerun the untouched sample. V1 disposition: graph reconstruction and user-facing example exports reproduced; close the audit gap before final validation.

## Reproduction

Save the code below as `check.py` in scratch, then run `python /path/to/check.py` from the frozen project directory. The final monkeypatch is process-local; the checker does not write to the project.

```python
import itertools
import json
from pathlib import Path
import subprocess, sys
sys.path.insert(0, str(Path.cwd()))
import postmarks as pm
from postmarks import Trace, Event, TraceError
files = [str(Path("examples") / f"{x}.jsonl") for x in ("desk","editor","press")]
for args, fixture in [(["clocks"],"clocks"),(["audit"],"audit"),(["compare","approve","pitch"],"compare-approve-pitch"),(["compare","edit","read"],"compare-edit-read"),(["concurrent","edit"],"concurrent-edit")]:
    got=subprocess.run([sys.executable,"postmarks.py",*args,*files],capture_output=True,check=True)
    assert json.loads(got.stdout)==json.loads(Path(f"evidence/{fixture}.json").read_text())
for fixture in ["cycle","open"]:
    got=subprocess.run([sys.executable,"postmarks.py","audit","examples/"+fixture+".jsonl"],capture_output=True)
    assert got.returncode==1 and json.loads(got.stderr)==json.loads(Path(f"evidence/{fixture}.json").read_text())
print("7 CLI reports equal after reopening JSON")
ids="srSR"
passed=cycles=queries=0
for lanes in itertools.product("ab",repeat=4):
 for order in itertools.permutations(range(4)):
    seq={"a":0,"b":0}
    rows=[]
    edges=[(0,1),(2,3)]
    last={}
    for i in order:
        seq[lanes[i]]+=1
        if lanes[i] in last:
            edges.append((last[lanes[i]], i))
        last[lanes[i]]=i
        rows.append(Event(ids[i],lanes[i],seq[lanes[i]],"send" if i%2==0 else "receive",str(i//2)))
    dist=[[100]*4 for _ in ids]
    for a,b in edges:dist[a][b]=1
    for k in range(4):
     for i in range(4):
      for j in range(4):
       dist[i][j]=min(dist[i][j],dist[i][k]+dist[k][j])
    if any(dist[i][i]<100 for i in range(4)):
        try: Trace(rows)
        except TraceError as e:
            ring=e.report['cycle']
            assert ring and all((ids.index(ed['start']),ids.index(ed['end'])) in edges and ed['end']==ring[(n+1)%len(ring)]['start'] for n,ed in enumerate(ring))
            cycles+=1
        else: raise AssertionError("cycle accepted")
        continue
    t=Trace(rows)
    for a,b in itertools.product(range(4),repeat=2):
        r=t.compare(ids[a],ids[b])
        want="same" if a==b else "before" if dist[a][b]<100 else "after" if dist[b][a]<100 else "concurrent"
        assert r['relation']==want
        if 'chain' in r: assert len(r['chain'])==min(dist[a][b],dist[b][a])
        queries+=1
    passed+=1
print("total",passed+cycles,"acyclic",passed,"cycle",cycles,"pair_queries",queries)
trace=Trace([Event("s","A",1,"send","m"),Event("r","B",1,"receive","m")])
original=pm.relation
pm.relation=lambda a,b:"concurrent" if original(a,b)=="after" else original(a,b)
res=trace.audit()
print("fault injection after->concurrent",res)

```
