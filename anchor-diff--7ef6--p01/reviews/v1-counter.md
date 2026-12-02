# P01 independent research review — Anchor Diff

Reviewer `/root/ref_counter` · candidate V1 · source `ff11a0e3f2c51e5468513217d1b1058bab969dbf` · 2026-12-01 UTC. Clean personal copy from the provided immutable snapshot. CPython 3.12.14, Linux 6.18.64 x86_64, standard library.

**Verdict — supported on the registered suite.** The paper reports the thresholds as met in prose. Its CSV holds row-level evidence and has no standalone conclusion label.

The published verifier passed all 5 tests, including 3,969 ordered pairs, regeneration of the V0/V1 data, public CLI replay and corruption rejection. I recomputed the V1 denominators from the CSV. Four families have 24 rows each, plus one crossing fixture, for 97 comparisons and 291 replays. The 24 local cases comprise two lengths at 12 shared seed indexes. Median local DP-work ratio was 0.0018554308525365265 (0.185543%). Worst local edit-cost ratio was 1.0. Both satisfy the protocol.

**Low severity, missing comparator stress case.** Exhaustively scanning independent four-symbol-position binary sequences found source `aaaa` and target `abaa`. The full and anchor methods used 2 edits each, while SequenceMatcher used 4. Replacing the second character costs one deletion plus one insertion. The result qualifies the corpus observation that SequenceMatcher achieved the optimum on every registered case. Add this separately identified follow-up as a comparator stress fixture, retain the original denominator, and mark the primary conclusion explicitly.

## Reproduction

Run in the candidate project directory `anchor-diff--7ef6--p01`. I ran `python verify.py` and then this independent script with the project directory on `PYTHONPATH`.

```sh
PYTHONPATH=. python - <<'PYTHON'
from anchor_diff import compare
from itertools import product
from statistics import median
import csv
from collections import Counter
rows=list(csv.DictReader(open('evidence/v1.csv')))
local=[r for r in rows if r['family']=='local']
print(Counter(r['family'] for r in rows),sum(int(r['replayed']) for r in rows),median(int(r['anchor_cells'])/int(r['full_cells']) for r in local),max(int(r['anchor_edits'])/int(r['full_edits']) for r in local))
words=[''.join(x) for x in product('ab', repeat=4)]
for a in words:
 for b in words:
  costs={m:r['edits'] for m,r in compare(list(a),list(b))['methods'].items()}
  if costs['sequence']>costs['full']:
   print(a,b,costs)
   break
 else: continue
 break
PYTHON
```
