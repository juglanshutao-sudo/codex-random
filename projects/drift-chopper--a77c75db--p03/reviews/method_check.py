"""Recompute published metrics with independent least squares and a paired noise matrix."""
import csv
import math
from pathlib import Path
import random
import numpy as np

rng = random.Random(4107)
bank = np.array([[rng.gauss(0,1) for _ in range(4)] for _ in range(10_000)])
rows = list(csv.DictReader(Path("evidence/conditions.csv").read_text().splitlines()))
metric_err = 0.
mean_z = 0.
var_z = 0.
for r in rows:
    t = np.array([float(v) for v in r["times_s"].split("|")])
    signs = np.array([1,-1,1,-1] if r["method"] == "two_AB" else [1,-1,-1,1])
    w = signs/4
    if r["method"] == "ABBA_clock":
        # Solve three constraints on four unknowns directly using SVD.
        A = np.stack((signs,np.ones(4),t))
        w, *_ = np.linalg.lstsq(A,[1,0,0],rcond=None)
    sigma, a, q = (float(r[key]) for key in ("noise_sd_uv","slope_uv_s","quadratic_uv_s2"))
    n = int(r["n"])
    bias = w @ (10*signs+12+a*t+q*t*t)-10
    variance = sigma**2*(w @ w)
    y = (10*signs+12+a*t+q*t*t+sigma*bank[:n]) @ w
    error = y-10
    sample_var = np.var(y,ddof=1) if n > 1 else 0
    values = [bias,variance,bias*bias+variance,np.mean(error),sample_var,np.mean(error**2)]
    columns = ["theory_bias_uv","theory_var_uv2","theory_mse_uv2","sample_bias_uv",
               "sample_var_uv2","sample_mse_uv2"]
    metric_err = max(metric_err,max(abs(val-float(r[col])) for val,col in zip(values,columns)))
    if n>1:
        mean_z = max(mean_z,abs(np.mean(error)-bias)/math.sqrt(variance/n))
        var_z = max(var_z,abs(sample_var-variance)/(variance*math.sqrt(2/(n-1))))

print(f"reconstructed {len(rows)} x 6 metrics; max abs deviation {metric_err:.3g}")
print(f"max |z| of mean / sample variance on noisy conditions {mean_z:.4f} / {var_z:.4f}")
assert metric_err < 1e-12 and max(mean_z,var_z) < 4

sweep = list(csv.DictReader(Path("evidence/timing-sweep.csv").read_text().splitlines()))
assert len(sweep) == 19
worst = 0.
for r in sweep:
    shift = float(r["shift_s"])
    worst = max(worst, abs(float(r["equal_linear_s"])-shift/2),
                abs(float(r["clock_linear_s"])),
                abs(float(r["clock_var_factor"])-(1/4+shift**2/20)))
    if shift:
        worst = max(worst,abs(float(r["crossover_slope_at_sigma1_uv_s"])-1/math.sqrt(5)))
print(f"19-point fixed-span analytic sweep max abs deviation {worst:.3g}")
assert worst < 1e-11
for cond in ("late_linear_noise","late_noise"):
    print(cond,[(r["method"],round(float(r["sample_mse_uv2"]),5))
                for r in rows if r["condition"]==cond])
t = np.array([0.,1.,2.,4.])
s = np.array([1.,-1.,-1.,1.])
corrected = np.linalg.lstsq(np.stack((s,np.ones(4),t)),[1,0,0],rcond=None)[0]
for method,w in (("equal",s/4),("clock",corrected)):
    bias = w @ (t-t*t/11)
    print(f"q=-1/11,slope=1,sigma=1 {method} bias={bias:.12g} MSE={w@w+bias*bias:.12g}")
