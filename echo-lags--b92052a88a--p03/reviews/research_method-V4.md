# P03 V4 independent methods review

**通过（共同滤波时滞实验、输入滤波诊断及已经复验的数值尺度范围）。** Reviewer `/root/research_method`. Frozen V4 `84c7a0530a7b4ed669f2c58744f1090ffcaef794` compared with my V3 `81b4d8723cb5ed3e5ad82b196e68d6cf99c4aecd` and V1 `fc6fa873b563610df78db56185bc071ca42860d1`. Used an independent extracted project on Linux, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8.

I ran the official river analysis and independently reconstructed both tests from the exported residual ACF:

```sh
python echo_lags.py inspect --csv examples/delaware.csv --max-lag 8 --out river
python - <<'PY'
import csv
from scipy.stats import chi2
rows=list(csv.DictReader(open('river/input_acf.csv')))
for h in [9,10]:
    q=90*92*sum(float(r['fitted_input_residual_acf'])**2/(90-int(r['lag'])) for r in rows[:h])
    print(h,q,h-1,chi2.sf(q,h-1))
PY
```

| Residual diagnostic | Q | Adjusted chi-square df | Approximate p | 5% flag |
|---|---:|---:|---:|---|
| River, implemented 10 lags | 16.554451430716124 | 9 | .05616789824332056 | No |
| River, counterfactual 9 lags | 16.026117888908633 | 8 | .042007806675685724 | Yes |
| Seed-6 series from my V1 report, 40 observations and 7 lags | 3.7264753194380384 | 6 | .7136342883471531 | No |

The CLI printed “Q(10) = 16.554, df = 9, approx. p = 0.05617” for the river and “Q(7) = 3.726, df = 6” for both 40-row files. I opened the frozen river PNG; all ten bars and the corrected caption are visible. The freshly regenerated PNG matched that archived image byte for byte. README, methodology and stage record distinguish the two quantities. The V3 issue is closed.

For all three observation runs (river, seed-6 baseline, same seed plus 5e15), the V4 numerical files `summary.json`, `input_acf.csv` and `ccf.csv` were byte-identical to the corresponding independently generated V3 checks. I also reran the V1 normal- and tiny-unit condition files through `echo_lags.py study --config ... --out ...`. Each reproduced its previous full trial ledger, sample/population profiles and numerical summary byte for byte. The raw/fitted recovery counts were 1/3 and 2/3 for both units. These checks retain both V1 fixes.

The diagnostic now reports the portmanteau order and adjusted degrees of freedom in the same form as an independent reconstruction. Its p-value is an asymptotic input-filter diagnostic; it cannot establish whitening or a physical river travel time. The study's fixed AR(1) family, paired common-anchor comparison and held-out simulated null calibration define its scientific scope.

I separately ran `OPENBLAS_NUM_THREADS=1 python -B verify.py` in the frozen V4 snapshot. It exited 0, reproducing the 13,185 trial rows, 15 thresholds, 400 diagnostic records and all 26 pilot comparisons. Its new 10-, 7- and 6-lag CLI tests and the nine-lag counterfactual passed.
