# Independent final reproduction review

Reviewer task `/root/reproduce` · 2026-12-02 UTC · frozen candidate `4690b6474a605a5f7bd93762257a0c5b2a88b8a0`

**Verdict at the reviewed commit.** The registered study and precision sweep reproduce byte for byte. The original valid millisecond epoch input now produces the same CSV as a zero-origin record, and its phase-input equivalent agrees. All seven unit tests passed. The example-analysis fixture still contains three V1 rounding values and needs a current-version label or refresh.

The 30 study cells reproduced a maximum absolute deviation of 1.7729 Monte Carlo standard errors. The maximum paired OHVAR change was 1.88e−15 of the noise floor. All five study files, including the compressed per-record trials, matched. The separate 20-row precision table matched too. In the last command below, the three OHVAR results at m = 4, 48, 64 changed at the last decimal digits. Maximum relative difference was 4.45e−16. The integer indices, time scales, methods and term counts agreed throughout. The final decimal reader retains precision that the original binary64 parser discarded.

A genuinely uneven millisecond grid returned 2. The zero variance and positive subnormal output from input 1e−160 succeeded. Inputs 1e−162 and 1e−200 underflowed binary64 variance and returned 2. Input 1e250 overflowed the output and 1e−6000 underflowed the input conversion. Both also returned 2. Every rejected case emitted zero stdout bytes. The findings establish the specified synthetic experiment and the exercised numerical limits.

## Frozen checkout and reproduction commands

From an empty scratch directory with Python 3.12.14. Numerical projects used NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8 where required.

```sh
cd /workspace/codex-random
mkdir -p /tmp/repro-b19e-final-1
git archive 4690b6474a605a5f7bd93762257a0c5b2a88b8a0 drift-null--b19e--p01 | tar -x -C /tmp/repro-b19e-final-1
cd /tmp/repro-b19e-final-1/drift-null--b19e--p01
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/repro-final-mpl XDG_CACHE_HOME=/tmp/repro-final-cache
python3 drift_null.py study rerun
diff -rq rerun evidence/study
python3 precision_study.py > precision.csv
cmp precision.csv evidence/precision-sweep.csv
python3 -m unittest -v
python3 drift_null.py analyze evidence/study/example-ramp.csv --m 4 16 48 64 96 > computed-example.csv
diff -u evidence/example-analysis.csv computed-example.csv
```

## Additional reviewer probe

Executed in the extracted directory, with each public CLI invocation in a fresh process.

```sh
python3 -B - <<'PY'
from pathlib import Path
import csv, io, math, subprocess, sys
def run(rows,header="fractional_frequency"):
    f=Path("review-input.csv")
    f.write_text("time_s,"+header+"\n"+"".join(f"{t},{y}\n" for t,y in rows))
    return subprocess.run([sys.executable,"drift_null.py","analyze",str(f),"--m","1"],capture_output=True,text=True)
reports=[]
for base in (0,1700000000):
    out=run([(f"{base}.{i:03}",i%2) for i in range(5)])
    assert out.returncode==0
    reports.append(out.stdout)
assert reports[0]==reports[1]
phase=run([(f"1700000000.{i:03}",v) for i,v in enumerate(("0","0",".001",".001",".002",".002"))],"phase_s")
assert phase.stdout==reports[0]
assert run([("1700000000.000",0),("1700000000.001",1),("1700000000.003",0)]).returncode==2
for y, expected in (("0",0),("1e-160",0),("1e-162",2),("1e-200",2),("1e250",2),("1e-6000",2)):
    out=run([(0,0),(1,y)])
    assert out.returncode==expected,(y,out.stderr)
    if expected: assert not out.stdout
    else:
        v=float(next(csv.DictReader(io.StringIO(out.stdout)))["variance"])
        assert (v>0)==(y!="0")
    print(y, out.returncode)
print("epoch translation, irregular timestamp and phase-to-frequency checks passed")
PY
```
