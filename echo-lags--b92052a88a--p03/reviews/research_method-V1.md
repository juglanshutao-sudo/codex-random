# P03 V1 independent methods review

Reviewer `/root/research_method` · frozen commit `fc6fa873b563610df78db56185bc071ca42860d1` · isolated tracked-blob extraction · Linux, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8. I did not implement the project.

**Verdict:** revise two numerical transformations that change delay inferences for accepted inputs. The archived scientific comparison reproduced. Before reading implementation I opened both saved figures. The trial figure reveals the broad original peak and two filtered maxima at 4 and 6. The short/noisy exception is visible in the separate interval panel. In the observed river plot the common peak persists at lag zero after filtering and drops sharply by lag one.

`python -B verify.py` passed the 33 independent CCFs, all 13,185 archived records, 15 thresholds and alarm totals, five full replayed conditions and river data. All methods share signal draws and physical response anchors. The known AR coefficient is a diagnostic oracle. Method-specific null maxima are estimated on separate streams from the test records. Exact-hit counts, both-significant counts and the conservative paired interval are distinct outputs. The documented convention on intercepts and positive delay agrees with the code. The finite-data conclusions in the saved default study survive these checks.

**M1. Changing the numeric origin changes both detected lags in the observed-data workflow.** Run the following independent data generator, followed by two CLI calls from the project root:

```sh
python - <<'PY'
import numpy as np
rng=np.random.default_rng(6)
x=rng.integers(-2,3,40)
y=rng.integers(-2,3,40)
for name,offset in [('base',0),('offset',5_000_000_000_000_000)]:
    xy=np.column_stack((x+offset,y+offset))
    np.savetxt(name+'.csv',xy,delimiter=',',fmt='%d',header='x,y',comments='')
    assert np.array_equal(xy.astype(float)-offset,np.column_stack((x,y)))
PY
python echo_lags.py inspect --csv base.csv --max-lag 6 --out check-base
python echo_lags.py inspect --csv offset.csv --max-lag 6 --out check-offset
```

Exact input differences are preserved by the binary64 CSV parser. The raw top two change from [2,5] to [4,5], and the fitted top two from [2,3] to [4,2]. The fitted lag-4 coefficient changes from .061184893176962386 to .12691161891212197. Pearson correlations and fitted AR-with-intercept slopes are invariant under a constant added to the series. In `model.py:center_scale` dividing by the raw maximum before removing the large offset rounds low-order differences. The study's existing affine test did not exercise the risk. Centre around a representable anchor using a scale-safe mechanism, and propagate that into the standardisation used by the plot. Require equality of the top pairs and of all coefficients to 1e-10 for this case.

**M2. Changing response units crashes the theoretical benchmark for a supported, nonconstant model.** Fresh output directory; tiny units leave all correlations and rank decisions invariant:

```sh
cat > tiny.json <<'JSON'
[{"n":48,"rho":0.5,"b1":1e-200,"b2":5e-201,"noise":5e-201,"trials":3,"calibration":19,"audit":3}]
JSON
python echo_lags.py study --config tiny.json --out check-tiny
```

V1 exits 1 with uncaught `ZeroDivisionError` in `model.py:population`, calculating C/sqrt(vx*vy). The nonzero response amplitudes and noise have a common factor 1e-200, which squares to zero in float64. The corresponding unit coefficients (1,.5,.5) define exactly the same population CCF. Normalize the response-unit parameters before quadratic calculations and compare the two full runs with equal seeds; require finite matching population profiles, hit and detection counts, and saved outputs. These fixes improve the reliability of inference when users apply the comparable CCF workflows from the cited references to their own physical units.
