# P02 independent research review — Centered Moments

Reviewer `/root/ref_counter` · candidate V1 · source `ff11a0e3f2c51e5468513217d1b1058bab969dbf` · 2026-12-01 UTC. Clean personal copy from the provided immutable snapshot. CPython 3.12.14, Linux 6.18.64 x86_64, standard library.

**Verdict — supported on the registered suite.** The machine-readable summary exposes `primary_pass: true` and the study command labels the hypothesis passed. All 8 kernel tests passed. The public verifier regenerated the V0 probe, 96 trials, six edge outcomes, traced demo and CLI checks.

The CSV contains 24 trials at each of four offsets, 48 sorted and 48 shuffled trials in all, over 12 distinct seed values. At offsets 10⁹ and 10¹² the raw-to-balanced median absolute-error ratios recomputed from exact error fractions were 36,759,678,752.64619 and 31,510,484,876,229.863. Negative raw estimates occurred 13/24 and 14/24 times, respectively. The file's 96 rows do not constitute 96 independently generated noises.

**Low severity, numerical depth gap.** Two adjacent, exactly representable binary64 integers, 9007199254740992 and 9007199254740994, have exact sample variance 2. Sequential Welford returned 4.0 in ascending order and 0.0 in descending order. Two-pass returned 4.0 in both orders. Each singleton-leaf merge returned exactly 2.0. Raw moments returned 3.602879701896397e16 in both cases. The exact midpoint rounds back to the first integer. This gives a compact demonstration of order sensitivity even with zero storage error. Include it as a supplemental regression and keep the published 96-row gate unchanged.

## Reproduction

Run in the candidate project directory `centered-moments--7ef6--p02`. I ran `python verify.py` and then this independent script with the project directory on `PYTHONPATH`.

```sh
PYTHONPATH=. python - <<'PYTHON'
from moments import analyze
from fractions import Fraction as F
from statistics import median
from collections import Counter
import csv
rows=list(csv.DictReader(open('evidence/trials.csv')))
print(Counter(r['offset'] for r in rows),Counter(r['order'] for r in rows),len({r['seed'] for r in rows}))
for off in dict.fromkeys(r['offset'] for r in rows):
 group=[r for r in rows if r['offset']==off]
 print(off, float(median(F(r['raw_abs']) for r in group)/median(F(r['balanced_abs']) for r in group)), sum(float(r['raw'])<0 for r in group))
for raw in [[2**53,2**53+2],[2**53+2,2**53]]:
 d=analyze(list(map(F,raw)),chunk=1)
 print(raw,d['reference_exact'],{m:v['value'] for m,v in d['methods'].items()})
PYTHON
```
