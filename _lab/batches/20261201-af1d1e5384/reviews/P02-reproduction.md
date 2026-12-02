# P02 independent reproduction · Shard Census

Reviewer C (`/root/research_reproduce`), independent reproduction and counterexamples. Frozen commit `03cb1ec9b6ac998db540876e9ea6e93ba16fc709`. Environment was CPython 3.12.14, Linux 6.18.64, x86_64, glibc 2.41. The optional scientific libraries were SciPy 1.17.0, Matplotlib 3.10.8 and mpmath 1.3.0. I extracted the tracked project from the stated commit into a separate temporary directory and ran the commands below there.

```sh
mkdir -p /tmp/af-researcher-c
git archive 03cb1ec9b6ac998db540876e9ea6e93ba16fc709 shard-census--af1d--p02 | tar -x -C /tmp/af-researcher-c
cd /tmp/af-researcher-c/shard-census--af1d--p02
```

## Replay of the registered grid

```sh
python3 -B lab.py sweep --csv /tmp/af-researcher-c/p02.csv > /tmp/af-researcher-c/p02-summary.json
cmp evidence/trials.csv /tmp/af-researcher-c/p02.csv
cmp evidence/summary.json /tmp/af-researcher-c/p02-summary.json
python3 -B lab.py compare example.json --k 3 --page 2 --seed 0 --trace > /tmp/af-researcher-c/p02-example.json
cmp evidence/example-output.json /tmp/af-researcher-c/p02-example.json
python3 -B -m unittest -v
```

All three byte comparisons returned 0. All nine tests passed. The complete CSV SHA-256 was `a715203cef0d3016d988bd4ef17fe6f9f476916dd5e63ec1a66efc164222aafa`. Recomputing 1 − paged_bytes/eager_bytes from raw measurements for the registered page, shard counts and overlap percentages gave 32 primary rows and a median of 0.8442307692307692. All 288 rows matched the raw-ID signature oracle.

## Independent workload boundary

This test drives the public CLI using two disjoint workloads absent from the equal-sized registered grid.

```python
import json, subprocess, sys
from pathlib import Path
for label, shards in [('short', [[s] for s in range(8)]),
                      ('skew', [list(range(256))] + [[] for _ in range(7)])]:
    path = Path('/tmp/af-researcher-c/p02-boundary.json')
    path.write_text(json.dumps(shards))
    d = json.loads(subprocess.check_output([sys.executable, 'lab.py', 'compare',
                   str(path), '--k', '64', '--page', '8', '--trace']))
    assert sum(p['count'] for p in d['page_trace']) * 8 == d['paged_bytes']
    print(label, d['truth'], d['eager_bytes'], d['paged_bytes'],
          d['eager_requests'], d['paged_requests'], d['oracle_match'])
```

| Fixture | Truth | Eager / paged bytes | Eager / paged requests | Oracle |
| --- | ---: | ---: | ---: | --- |
| Eight disjoint singletons | 8 | 64 / 64 | 8 / 8 | Match |
| One active shard, seven empty | 256 | 520 / 520 | 8 / 16 | Match |

The first-page cost exhausts all short shards. In the skewed case the algorithm must fetch the entire one active sketch. Zero overlap therefore yields zero savings on both fixtures. The protocol already specifies fixed occupancy in `evidence/protocol.md`. The README’s decision section could add the second row to make occupancy dependence easier to recognize when supplying real inputs.

**Verdict.** The registered result reproduces, and the independent boundary challenges the extension to skewed shards. There is no correctness correction required from these two counterexamples. If the scope expands, include shard occupancy as an experimental factor and repeat the traced comparisons above.
