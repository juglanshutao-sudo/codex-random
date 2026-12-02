"""Draw the main comparison from saved CSVs. Optional matplotlib dependency."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent / "evidence"
with (root / "fixture.csv").open() as f:
    fixture = list(csv.DictReader(f))
with (root / "contrasts.csv").open() as f:
    contrasts = list(csv.DictReader(f))
fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
colors = ["#31638a", "#c15c2b", "#5a7958"]
for method, color in zip(("multinomial", "stratified", "systematic"), colors):
    rows = [r for r in fixture if r["method"] == method and r["order"] == "alternating"]
    n = [int(r["n"]) for r in rows]
    left.plot(n, [float(r["analytic_C2"]) for r in rows], color=color, lw=1.5)
    left.scatter(n, [float(r["mse_C2"]) for r in rows], color=color, label=method, zorder=3)
left.set(xscale="log", yscale="log", xlabel="Particles", ylabel="Resampling MSE (°C²)",
         title="Alternating cloud")
left.set_xticks(n, labels=n)
left.minorticks_off()
left.legend(frameon=False)
selected = [r for r in contrasts if r["order"] == "sorted" and r["method"] == "stratified"
            and r["baseline_method"] == "multinomial"]
for y, row in enumerate(selected):
    estimate, lo, hi = [float(row[k]) for k in ("delta_mse_C2", "low95_C2", "high95_C2")]
    color = colors[1] if row["preregistered"] == "1" else colors[0]
    right.plot([lo, hi], [y, y], color=color, lw=2)
    right.scatter(estimate, y, color=color, zorder=3)
right.axvline(0, color="0.5", ls="--", lw=1)
right.set_yticks(range(len(selected)), [f"{r['regime']} · N={r['n']}" for r in selected])
right.invert_yaxis()
right.set(xlabel="Difference in Kalman-reference MSE (°C²)", title="Sorted stratified minus native multinomial")
for axis in (left, right):
    axis.spines[["top","right"]].set_visible(False)
    axis.grid(axis="x", alpha=0.18)
fig.savefig(root / "main-result.png", dpi=145)
