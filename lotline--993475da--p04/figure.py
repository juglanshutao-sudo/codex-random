"""Regenerate the readme figure. Optional dependency: matplotlib."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

HERE = Path(__file__).resolve().parent
with (HERE / "evidence/study/summary.csv").open() as fp:
    rows = list(csv.DictReader(fp))
fig, ax = plt.subplots(figsize=(8.2, 4.3), constrained_layout=True)
colors = ["#176b76", "#7755a0", "#b75021"]
for law, name, color, offset in zip(("constant", "exponential", "mixed"),
                                    ("Fixed basket", "Exponential", "Mixed baskets"),
                                    colors, (-0.012, 0, 0.012)):
    cell = [r for r in rows if r["law"] == law]
    x = [float(r["load"]) + offset for r in cell]
    y = [float(r["delta"]) for r in cell]
    err = [[d - float(r["ci_low"]) for d, r in zip(y, cell)],
           [float(r["ci_high"]) - d for d, r in zip(y, cell)]]
    ax.errorbar(x, y, yerr=err, label=name, marker="o", ls="none", color=color,
                capsize=4, elinewidth=1.6, markersize=6)
ax.axhline(.25, color="#43433e", lw=1, ls="--", label="15-second margin")
ax.set(xticks=[.55, .80, .92], xticklabels=["55%", "80%", "92%"], xlim=(.49, .98),
       ylim=(-.04, 2.7), xlabel="Offered load per checkout",
       ylabel="Shortest-line p95 minus pooled p95 (min)")
ax.set_title("How much waiting does one line save at the 95th percentile?", loc="left", pad=14)
ax.grid(axis="y", color="#dcdcd6", alpha=.8)
ax.set_axisbelow(True)
ax.yaxis.set_major_locator(MultipleLocator(.5))
ax.spines[["right", "top"]].set_visible(False)
ax.legend(ncol=2, frameon=False, loc="upper left", fontsize=9)
fig.savefig(HERE / "evidence/p95.png", dpi=155, facecolor="white")
