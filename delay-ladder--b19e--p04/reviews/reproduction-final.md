# Independent final reproduction review

Reviewer task `/root/reproduce` · 2026-12-02 UTC · frozen candidate `1524b6acb868e6d32a06f8474fafa12e473507dc`

**Verdict at the reviewed commit.** All three prior waveform counterexamples are resolved. The frozen registered and exploratory evidence reproduces. A newly tested large but representable time scale causes an accepted custom CSV to contain 111 infinite timestamps. The custom trace export requires an arithmetic-order and output-range fix.

All six unit tests passed. The six registered CSVs and summary JSON, the regenerated figure, the V2 counterexample JSON and the three generated V3 comparison files matched the archive byte for byte. All six V3 code hashes matched. The V3 gamma comparison reported 27 more accurate cases and 9 ties in the registered 36 cells, and 18 more accurate cases in the 18 new cells. This comparison measures finite grids. An off-grid single-stage estimate agreed with 0.28 ln(2) ns, and a mismatched input list returned 2.

The project checker used separate CLI processes and compared every exported voltage and three crossings to independently assembled physical nodal equations. The 17-stage/169.49821894442, 32-stage/12 and near-repeated two-pole cases all selected the phase-chain evaluator. Maximum absolute voltage differences were 7.11e−15, 1.44e−14 and 1.19e−14 V. The 8-stage control selected the modal evaluator and differed by at most 1.13e−14 V. This closes the initial nonmonotonicity defect.

With a single 1e307 Ω resistor and 1000 pF capacitor the CLI returned 0, correctly reporting E = 1e307 ns. The final requested time 4E = 4e307 ns fits binary64, yet the recorded final CSV time was inf. Multiplication in E*i/32 overflowed before division. Compute the normalized time fraction first, check generated outputs for finiteness, and reject unrepresentable custom results before creating their CSV. The registered and exploratory component ranges avoid this defect.

## Frozen checkout and reproduction commands

From an empty scratch directory with Python 3.12.14. Numerical projects used NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8 where required.

```sh
cd /workspace/codex-random
mkdir -p /tmp/repro-b19e-final-4
git archive 1524b6acb868e6d32a06f8474fafa12e473507dc delay-ladder--b19e--p04 | tar -x -C /tmp/repro-b19e-final-4
cd /tmp/repro-b19e-final-4/delay-ladder--b19e--p04
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/repro-final-mpl XDG_CACHE_HOME=/tmp/repro-final-cache
python3 ladder.py study --out rerun
for f in analytic.csv cases.csv components.csv poles.csv refinement.csv summary.json traces.csv; do cmp rerun/$f evidence/v1/$f || exit 1; done
python3 check_custom.py > rerun/custom-checks.json
cmp rerun/custom-checks.json evidence/v2/custom-checks.json
python3 ladder.py compare --out extra
for f in matched_elmore.csv two_moments.csv comparison.json; do cmp extra/$f evidence/v3/$f || exit 1; done
python3 -m unittest -v
sha256sum -c evidence/v3/SHA256SUMS
sha256sum evidence/v1/result.png > result.before
python3 plot_results.py
sha256sum -c result.before
```

## Additional reviewer probe

Executed in the extracted directory, with each public CLI invocation in a fresh process.

```sh
python3 -B - <<'PY'
import csv, json, math, subprocess, sys
from pathlib import Path
p=Path("huge-review.csv")
out=subprocess.run([sys.executable,"ladder.py","case","--r-ohm","1e307","--c-pf","1000","--trace",str(p)],capture_output=True,text=True)
print("exit",out.returncode)
if out.returncode==0:
    e=json.loads(out.stdout)["elmore_ns"]
    rows=list(csv.DictReader(p.open()))
    print("nonfinite time_ns",sum(not math.isfinite(float(r["time_ns"])) for r in rows),"expected final",4*e,"actual final",rows[-1]["time_ns"])
for key in ("custom-checks","comparison"):
    path=Path("rerun/custom-checks.json") if key=="custom-checks" else Path("extra/comparison.json")
    data=json.loads(path.read_text())
    if key=="custom-checks":
        for r in data:
            assert r["max_trace_discrepancy_V"]<1e-8 and r["max_crossing_residual_V"]<1e-8
            print(r["stages"],r["taper"],r["evaluation"],r["max_trace_discrepancy_V"])
    else:
        assert data["registered"]["rows"]==36 and data["new_grid"]["rows"]==18 and data["moment_identity_passed"]
solo=json.loads(subprocess.check_output([sys.executable,"ladder.py","estimate","--r-ohm","35","--c-pf","8"]))
assert math.isclose(solo["gamma_t50_ns"],math.log(2)*.28,rel_tol=1e-14)
invalid=subprocess.run([sys.executable,"ladder.py","estimate","--r-ohm","35,600","--c-pf","8"],capture_output=True)
assert invalid.returncode==2 and not invalid.stdout
PY
```
