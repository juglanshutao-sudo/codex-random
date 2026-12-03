# P02 V1 independent methods review

Reviewer `/root/research_method` · frozen commit `f4a1f43f5ce94849da32c6c52c4a6eb91dd0b35c` · isolated tracked-blob extraction · Linux, CPython 3.12.14, NumPy 2.3.5. I did not implement the project.

**Verdict:** revise unit scaling in the reported derivative-noise gain. The archived experiment passed. Before inspecting code, I opened the figure. The left panel exposed quadratic endpoint leverage of about 8 versus 3 for the linear fit, and the right panel showed the ranking crossover including the two-point secant. The separate sign-error table explains a metric the figure does not plot.

`OPENBLAS_NUM_THREADS=1 python verify.py` passed polynomial reproduction at both ends, the measured CSV and partial-rank handling, and all 360 study entries including empirical MSE and wrong directions. I checked the common disturbance draws, fixed physical radius comparison, zero-weight boundary points and direct physical-coordinate fit used to check the scaled SVD. The band-independent secant repeats are identified in the documentation. The general LOESS reference does not guarantee a finite output noise SD under arbitrary scale changes; this project explicitly reports that quantity.

**M1. A change of measurement units produces a spurious zero uncertainty.** Reproduce with an independently constructed exact straight line:

```sh
cat > large-scale.csv <<'CSV'
x,y
-1e200,-1e200
0,0
1e200,1e200
CSV
python edge_slope.py fit large-scale.csv --target 0 --radius 1.5e200 --sigma 1e200 --out large-scale.json
python - <<'PY'
import json,math
for m in json.load(open("large-scale.json"))["methods"]:
    w=[r["derivative_weight"] for r in m["weights"]]
    print(m["method"],m["slope"],m["gain"],m["nominal_sd"],math.hypot(*w)*1e200)
PY
```

All three methods return status ok and slopes 1 to machine precision, but each gain and nominal SD are exactly zero. The secant's two weights are ±5e-201. Its gain is 7.071067811865475e-201, hence nominal SD 0.7071067811865475. The two SVD stencils agree to rounding under a scaled norm. The data, derivatives, gains and standard errors are all representable. `slope.py:Stencil.gain` and the rank-validity checks use an unscaled 2-norm whose intermediate squares underflow. Test this case and the reciprocal scaling of x and y; the latter can spuriously overflow the intermediate square. Use a stable norm consistently in gain computation and validation. All three SDs should agree with 1/√2 to 1e-10 at both scales.
