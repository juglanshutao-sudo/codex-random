# Independent reproduction review

Reviewer task `/root/reproduce` · 2026-12-01 UTC · project P01 · frozen commit `75f714fb4590bba721feed01706f93f44f6c025b`

**V1 verdict.** The registered synthetic experiment reproduces. The custom CSV analyzer requires a timestamp parsing fix. Two mathematically identical 1 ms cadences receive different acceptance decisions after an epoch offset.

## Frozen reproduction

I extracted the named project directly from its frozen Git tree to a scratch directory. Environment: Linux, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8. No project implementation was modified during these checks.

```sh
cd /workspace/codex-random
mkdir -p /tmp/repro-b19e-p01
git archive 75f714fb4590bba721feed01706f93f44f6c025b drift-null--b19e--p01 | tar -x -C /tmp/repro-b19e-p01
cd /tmp/repro-b19e-p01/drift-null--b19e--p01
export MPLCONFIGDIR=/tmp/mpl-repro-b19e OPENBLAS_NUM_THREADS=1
python3 drift_null.py study review-output && diff -rq evidence/study review-output && python3 drift_null.py analyze evidence/study/example-ramp.csv --m 4 16 48 64 96 > reproduced-analysis.csv && cmp evidence/example-analysis.csv reproduced-analysis.csv && python3 -m unittest -v && python3 v0.py
```

All five study files, including the compressed 15,360 trial rows, and the example CLI analysis matched byte for byte. The five unit tests passed. The full study printed `30 cells; max |mean - prediction| / MC SE = 1.7729` and `Maximum paired ramp OHVAR change / noise floor = 1.88e-15`. The V0 exact-arithmetic OHVAR for the three ramps was zero.

## Independent frequency-block oracle

Eight estimates agreed with exact rational sums on one irregular sequence of length 11, including final partial opportunities at the maximum averaging factors.

```sh
python3 - <<'PY'
from fractions import Fraction as Q
from drift_null import estimates
y=[5,0,1,7,-3,0,3,1,-7,9,1]
for m in range(1,len(y)//2+1):
    for key, w, div in [('oavar',(-1,1),2),('ohvar',(1,-2,1),6)]:
        starts=len(y)-len(w)*m+1
        if starts<1: continue
        vals=[sum(w[b]*sum(y[s+b*m:s+(b+1)*m]) for b in range(len(w))) for s in range(starts)]
        truth=Q(sum(t*t for t in vals),starts*div*m*m)
        assert abs(estimates(y,m)[key]-float(truth))<1e-14
print('8 unequal-window estimates matched direct rational weighted sums')
PY
```

### Epoch translation

The analyzer parses each decimal timestamp to binary64 before subtraction. Exactly 1 ms samples around 1,700,000,000 s then have unequal floating-point differences. Both files below represent the same physical cadence and data. The zero-origin case exited 0 with time `0.001`, OAVAR `0.5` and OHVAR `0.6666666666666666`. The epoch-origin case exited 2 with `timestamps must strictly increase on a uniform grid (rtol=1e-7)`. Change the interval calculation and test both an epoch offset and a genuinely unequal cadence. The synthetic study uses an integer-second centered time axis and is unaffected.

```sh
python3 - <<'PY'
from pathlib import Path
import subprocess,sys
for base in (0,1700000000):
 p=Path(f"epoch-{base}.csv")
 p.write_text("time_s,fractional_frequency\n"+"".join(f"{base}.{i:03d},{i%2}\n" for i in range(5)))
 r=subprocess.run([sys.executable,"drift_null.py","analyze",str(p),"--m","1"],capture_output=True,text=True)
 print(base,r.returncode,(r.stdout or r.stderr).strip())
PY
```
