"""Render distance sweep (optional dependency: matplotlib 3.10.8)."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root/"evidence/control_means.csv").open() as f:
    rows = [r for r in csv.DictReader(f) if r["cohort"] == "fresh" and r["group"] != "axis-control"]
radius = [int(r["radius_cm"]) for r in rows]
fig, ax = plt.subplots(figsize=(7.8, 4.2), layout="constrained")
for key, label, color, marker in (("single", "1-seat FIR", "#af4d25", "o"),
                                  ("multi", "5-seat FIR", "#006b74", "s"),
                                  ("gain5", "5-seat scalar gain", "#605b71", "^")):
    ax.plot(radius, [float(r[key]) for r in rows], label=label, color=color, marker=marker)
ax.set(title="Distance from the calibration centre", xlabel="Horizontal radius (cm)",
       ylabel="Mean impulse residual energy")
ax.set_xticks([0, 5, 10, 20, 30, 40])
ax.grid(axis="y", alpha=.25)
ax.legend(frameon=False)
fig.savefig(root/"evidence/distance.png", dpi=150)
