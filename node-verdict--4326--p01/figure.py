"""Plot the archived measurements. Optional dependency: matplotlib."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root / "evidence/summary.csv").open() as f:
    rows = [row for row in csv.DictReader(f) if row["function"] == "runge"]
fig, axes = plt.subplots(1, 2, figsize=(9, 3.7), layout="constrained")
for name, title, color, marker in (("uniform", "Equispaced", "#973f26", "o"),
                                    ("lobatto", "Chebyshev–Lobatto", "#216765", "s")):
    series = [row for row in rows if row["layout"] == name]
    degrees = [int(row["degree"]) for row in series]
    for ax, field in zip(axes, ("error_edge", "lambda")):
        ax.semilogy(degrees, [float(r[field]) for r in series], color=color, marker=marker,
                    label=title, lw=2, ms=5)
for ax, title, unit in zip(axes, ("Runge function near the edges", "Worst node-data perturbation"),
                           ("Maximum absolute error", "Sampled amplification factor")):
    ax.set(title=title, xlabel="Polynomial degree", ylabel=unit, xticks=degrees)
    ax.grid(axis="y", alpha=.2)
    ax.spines[["top", "right"]].set_visible(False)
axes[0].legend(frameon=False, loc="upper left")
fig.savefig(root / "comparison.png", dpi=160)
