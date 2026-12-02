# Independent reproduction review

Reviewer task `/root/reproduce` · 2026-12-01 UTC · project P04 · frozen commit `f008c93d58c271018547e4f63fbf8e570e899c83`

**V1 verdict.** The registered circuit sweep reproduces and all 108 threshold crossings agree with a separate solution of the physical equations. The custom case command accepts a high-contrast ladder and exports a physically impossible waveform. This requires a numerical conditioning or evaluation fix.

## Frozen reproduction

I extracted the named project directly from its frozen Git tree to a scratch directory. Environment: Linux, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8. No project implementation was modified during these checks.

```sh
cd /workspace/codex-random
mkdir -p /tmp/repro-b19e-p04
git archive f008c93d58c271018547e4f63fbf8e570e899c83 delay-ladder--b19e--p04 | tar -x -C /tmp/repro-b19e-p04
cd /tmp/repro-b19e-p04/delay-ladder--b19e--p04
export MPLCONFIGDIR=/tmp/mpl-repro-b19e OPENBLAS_NUM_THREADS=1
python3 ladder.py study --out review-output && for f in analytic.csv cases.csv components.csv poles.csv refinement.csv summary.json traces.csv; do cmp evidence/v1/$f review-output/$f || exit 1; done && python3 -m unittest -v
```

All six CSVs and the summary JSON matched byte for byte. All four unit tests and the six archived checks passed. The slow-pole group contained 14 distinct circuits with maximum absolute relative error 0.00686442. The 3 mixed-pole circuits ranged from 0.134086 to 0.249066. Thirteen parameter rows fell between the two groups.

## Independent physical-equation solution

A dense nonsymmetric matrix exponential, built directly from each stored component list, gave maximum absolute voltage error 7.645883925988528e−12 at the 108 archived crossing times. The calculation used no project eigensystem, residues or root finder.

```sh
OPENBLAS_NUM_THREADS=1 python3 - <<'PY'
import csv
from collections import defaultdict
import numpy as np
from scipy.linalg import expm
parts=defaultdict(list)
for row in csv.DictReader(open('review-output/components.csv')):
    parts[row['case']].append((float(row['resistance_ohm']),float(row['capacitance_pf'])))
errors=[]
for row in csv.DictReader(open('review-output/cases.csv')):
    h=parts[row['case']]
    C=np.array([c for _,c in h])
    G=np.zeros((len(h),len(h)))
    for i,(r,_) in enumerate(h):
        g=1000/r
        G[i,i]+=g
        if i: G[i-1,i-1]+=g; G[i,i-1]-=g; G[i-1,i]-=g
    A=G/C[:,None]
    for lvl in (10,50,90):
        v=1-(expm(-A*float(row[f't{lvl}_ns']))@np.ones(len(h)))[-1]
        errors.append(abs(v-lvl/100))
print('dense matrix exponential residual across',len(errors),'crossings:',max(errors))
assert max(errors)<1e-7
PY
```

### Accepted nonphysical custom waveform

The command below supplies positive shunt capacitances and series resistances in exactly the units required by the CLI. At 32 stages and taper 12 the CLI exited 0 and reported a zero pole-moment residual. The first six sampled voltages were `0, 1, 0.5, 0.25, 0, -0.0625`. The largest decrease between consecutive samples was `0.5 V`. A passive ladder with a positive step has a bounded, nondecreasing terminal step response. Large opposite modal weights cancel in binary64; a small signed weight-sum residual does not certify accuracy. Reject ill-conditioned evaluation or use a stable time response, with a regression on the actual exported trajectory. The final two commands also verified the archived PNG after rendering it in the scratch copy.

```sh
OPENBLAS_NUM_THREADS=1 python3 - <<'PY'
from model import components,response
import numpy as np, subprocess,sys
n,g=32,12
r,c=components(n,g,0)
args=[sys.executable,"ladder.py","case","--r-ohm",",".join(map(str,r)),"--c-pf",",".join(map(str,c)),"--trace","contrast.csv"]
z=subprocess.run(args,text=True,capture_output=True)
print("cli status",z.returncode, z.stdout or z.stderr)
from csv import DictReader
with open("contrast.csv") as f: v=[float(row["output_V"]) for row in DictReader(f)]
print("min(V), max(V), worst consecutive drop (V)",min(v),max(v), min(np.diff(v)))
print("first 10",v[:10])
PY
sha256sum evidence/v1/result.png > /tmp/repro-p04-before.sha && XDG_CACHE_HOME=/tmp/repro-p04-cache MPLCONFIGDIR=/tmp/mpl-repro-b19e python3 plot_results.py && sha256sum -c /tmp/repro-p04-before.sha
```
