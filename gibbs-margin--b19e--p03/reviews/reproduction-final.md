# Independent final reproduction review

Reviewer task `/root/reproduce` · 2026-12-02 UTC · frozen candidate `ea40b28fd999563839d94b4853930b1155092325`

**Verdict.** The four registered CSVs, verdict JSON, PNG, V2 width-check JSON and 26-row V3 continuum CSV reproduced byte for byte. H1, H2, H3 and the independent peak check passed. The diagnostic now exposes the actual magnitude of the original accepted coarse-grid error.

For duty 1/3 and K=14, the public command gave Dirichlet widths 0.04515667 (30 points), 0.02970424 (automatic 960-point refinement) and 0.02969378 (32,768 points). Corresponding Fejér widths were 0.08170929, 0.07193932 and 0.07192344. A fine-grid excursion stayed within the coarse-grid upper bound for both methods. The periodic interpolant bound concerns excursion, while the width comparison is empirical. Two nonnested grids can sample different maxima, including a slightly higher maximum on the coarser grid.

The CLI accepted its minimum and maximum legal grid sizes at K=1, rejected five invalid parameter combinations cleanly, and retained a null width for the 1/32 duty Fejér reconstruction at K=31. The registered continuum checks verified integrated squared errors by separate quadrature and a denser nested grid. No implementation finding remained for the original scope.

## Frozen checkout and reproduction commands

From an empty scratch directory with Python 3.12.14. Numerical projects used NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8 where required.

```sh
cd /workspace/codex-random
mkdir -p /tmp/repro-b19e-final-3
git archive ea40b28fd999563839d94b4853930b1155092325 gibbs-margin--b19e--p03 | tar -x -C /tmp/repro-b19e-final-3
cd /tmp/repro-b19e-final-3/gibbs-margin--b19e--p03
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/repro-final-mpl XDG_CACHE_HOME=/tmp/repro-final-cache
python3 margin.py experiment rerun
python3 figure.py rerun rerun/step-response.png
for f in pulses.csv controls.csv witness.csv sensitivity.csv verdict.json step-response.png; do cmp rerun/$f evidence/$f || exit 1; done
python3 review_checks.py > rerun/v2-checks.json
cmp rerun/v2-checks.json evidence/v2-checks.json
python3 continuous_checks.py rerun/continuous.csv
cmp rerun/continuous.csv evidence/continuous.csv
```

## Additional reviewer probe

Executed in the extracted directory, with each public CLI invocation in a fresh process.

```sh
python3 -B - <<'PY'
import json, math, subprocess, sys
def compare(d,k,n):
    return subprocess.run([sys.executable,"margin.py","compare","--duty",d,"--budget",str(k),"--points",str(n)],capture_output=True,text=True)
coarse, fine=[json.loads(compare("1/3",14,n).stdout) for n in (30,32768)]
for a,b in zip(coarse,fine):
    print(a["method"],a["width"],a["width_check"]["width"],b["width"])
    check=a["width_check"]
    assert check["status"]=="refined" and check["points"]==960 and check["threshold_availability_agrees"]
    assert abs(b["width"]-check["width"])<0.00003
    assert b["excursion"]<=a["continuous"]["excursion_upper"]+1e-12
    assert a["excursion"]<=b["continuous"]["excursion_upper"]+1e-12
    assert b["width_check"]["status"]=="single_grid"
lo=compare("1/2",1,4); hi=compare("1/2",1,1048576)
assert lo.returncode==hi.returncode==0
for settings in [("1/2",14,28),("1/2",14,31),("1/2",1,1048578),("1/2",2048,5000),("0",1,4)]:
    r=compare(*settings); assert r.returncode==2 and not r.stdout
s=json.loads(compare("1/32",31,16384).stdout)
assert s[1]["width"] is None
print("custom diagnostics, rejected bounds, allowed grid endpoints, unresolved narrow pulse passed")
PY
```
