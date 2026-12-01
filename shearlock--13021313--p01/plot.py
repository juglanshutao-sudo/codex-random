"""Render the preregistered sweep. Run after beam.py --output results/sweep.csv."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root = Path(__file__).resolve().parent
with (root / "results/sweep.csv").open() as f:
    rows = list(csv.DictReader(f))
fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
colors = {"full": "#923724", "midpoint": "#12675d"}
for rule in colors:
    vals = [r for r in rows if r["rule"] == rule and float(r["slenderness"]) == 100]
    axes[0].plot([int(r["elements"]) for r in vals], [float(r["ratio"]) for r in vals],
                 "o-", color=colors[rule], label=rule.capitalize())
axes[0].set(xscale="log", xlabel="Number of elements", ylabel="Tip compliance / continuum",
            title="A slender beam (L/t = 100)", ylim=(-.04, 1.08))
axes[0].legend(frameon=False)
vals = [r for r in rows if r["rule"] == "full"]
b = np.logspace(-3, 4, 200)
axes[1].plot(b, 1/(1+b), color="#282c33", label="Predicted 1/(1+β)")
axes[1].scatter([float(r["beta"]) for r in vals], [float(r["ratio"]) for r in vals],
                s=26, facecolors="none", edgecolors=colors["full"], label="36 assembled cases")
axes[1].set(xscale="log", yscale="log", xlabel="Element stiffness parameter β",
            ylabel="Tip compliance / continuum", title="Full integration across all meshes")
axes[1].legend(frameon=False)
for ax in axes:
    ax.grid(alpha=.2)
fig.savefig(root / "results/locking.png", dpi=145)
