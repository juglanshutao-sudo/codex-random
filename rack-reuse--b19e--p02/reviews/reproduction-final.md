# Independent final reproduction review

Reviewer task `/root/reproduce` · 2026-12-02 UTC · frozen candidate `a7c045d38d86b618100b6ab33f19030fe2654249`

**Verdict.** The original hypothesis and post-review pairing and locality results reproduce within the declared synthetic workload. All five unit tests passed. The three registered tables, event log, replay JSON, 45-row pairing table and 45-row locality table matched their frozen artifacts byte for byte.

I independently reconstructed each identity digest and measured byte denominator. For each seed the three layouts had the same ordered ID digest. At all three window sizes the warm-up and scored halves retained their separate histograms. The mean GD-minus-LRU byte-hit differences in the shuffled layout were −3.357035, −2.931260 and +0.847171 percentage points at windows 1, 16 and 128. These are paired interventions on the synthetic sequence; five workload seeds do not establish an empirical production distribution.

The original A(1), C(3), A(1) witness returned LRU hit bytes 0, 1 and 0 at capacities 0, 2 and 3. The project now documents the bypass/admit mechanism. This closes the original scope issue.

## Frozen checkout and reproduction commands

From an empty scratch directory with Python 3.12.14. Numerical projects used NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8 where required.

```sh
cd /workspace/codex-random
mkdir -p /tmp/repro-b19e-final-2
git archive a7c045d38d86b618100b6ab33f19030fe2654249 rack-reuse--b19e--p02 | tar -x -C /tmp/repro-b19e-final-2
cd /tmp/repro-b19e-final-2/rack-reuse--b19e--p02
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/repro-final-mpl XDG_CACHE_HOME=/tmp/repro-final-cache
python3 rack.py study rerun
for f in runs.csv paired.csv summary.csv; do cmp rerun/$f evidence/v1/$f || exit 1; done
cmp rerun/pairing.csv evidence/pairing.csv
python3 locality.py > locality.csv
cmp locality.csv evidence/locality.csv
python3 rack.py replay examples/large-reuse.csv --capacity 3 --events log.jsonl > replay.json
cmp log.jsonl evidence/v1/large-events.jsonl && cmp replay.json evidence/v1/large-replay.json
python3 -m unittest -v
```

## Additional reviewer probe

Executed in the extracted directory, with each public CLI invocation in a fresh process.

```sh
python3 -B - <<'PY'
import csv, hashlib, json, statistics, subprocess, sys
from collections import Counter
from pathlib import Path
from locality import cluster_part
from rack import generated
pair=list(csv.DictReader(open("rerun/pairing.csv")))
local=list(csv.DictReader(open("locality.csv")))
for row in pair:
    seed=int(row["seed"]); layout=row["layout"]
    trace=generated(seed,layout)
    identity=hashlib.sha256(json.dumps([k for k,s in trace],separators=(",",":")).encode()).hexdigest()
    assert identity==row["request_id_sha256"]
    assert sum(s for k,s in trace[1000:])==int(row["requested_bytes"])
    assert len({r["request_id_sha256"] for r in pair if r["seed"]==row["seed"]})==1
    for w in (1,16,128):
        for half in (trace[:1000],trace[1000:]):
            rearranged=cluster_part(half,w)
            assert Counter(half)==Counter(rearranged)
            if w==1: assert half==rearranged
for w in (1,16,128):
    print(w,statistics.mean(float(r["delta_byte_pp"]) for r in local if r["layout"]=="shuffled" and int(r["window"])==w))
Path("bypass.csv").write_text("id,size\na,1\nc,3\na,1\n")
for cap,expected in [(0,0),(2,1),(3,0)]:
    a=subprocess.check_output([sys.executable,"rack.py","replay","bypass.csv","--capacity",str(cap)])
    assert json.loads(a)["metrics"]["lru"]["hit_bytes"]==expected
print("45 pairings and independent capacities passed")
PY
```
