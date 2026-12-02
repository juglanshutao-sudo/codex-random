"""V0. Independent direct sums for the two readings of the Appendix F column."""
import csv
import math
import statistics
from pathlib import Path

with (Path(__file__).parent / "data/dtu-annex-f.csv").open() as f:
    rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
for correction in (0, (-0.13 + 0.91) / 2):
    x = [math.log(abs(r["building_pa"] - correction)) for r in rows]
    y = [math.log(r["envelope_flow_ls"]) for r in rows]
    n, log_c = statistics.linear_regression(x, y)
    c = math.exp(log_c)
    q50 = c * 50**n
    print(f"baseline={correction:.2f} Pa  Cenv={c:.6f}  n={n:.6f}  "
          f"Qenv50={q50:.5f} L/s  ACHenv50={3.6*q50/453.9:.6f} /h")
    print("errors %, denominator fitted flow:", [round(100 * math.expm1(b - log_c - n * a), 2) for a, b in zip(x, y)])
print("Printed coefficients: Cenv=15.95, CL=16.01 L/s/Pa^n; n=0.8234; V50=401 L/s; n50=3.180 /h")
