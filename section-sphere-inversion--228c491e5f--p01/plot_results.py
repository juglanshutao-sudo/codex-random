"""Optional figure regeneration; requires matplotlib. Input is the saved study CSV."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = Path(__file__).resolve().parent
with (here / "evidence/study/metrics.csv").open() as f:
    rows = [r for r in csv.DictReader(f) if r["path"] == "centers" and r["n"] == "800"]

fig, axes = plt.subplots(1, 2, figsize=(8.5, 3.9), sharey=True)
methods = [("naive", "Observed tail", "#5e5c64", "o"), ("geometry", "Geometry only", "#975514", "^"),
           ("size", "Hit bias only", "#7c558d", "v"), ("dual", "Both corrections", "#00726e", "s")]
for ax, fraction in zip(axes, ["0.25", "0.5"]):
    for method, label, color, marker in methods:
        series = [r for r in rows if r["fraction"] == fraction and r["method"] == method]
        ax.plot([float(r["ratio"]) for r in series], [float(r["rmse"]) for r in series],
                label=label, marker=marker, color=color, linewidth=1.8, markersize=5)
    ax.set_title(f"3D large-sphere fraction = {fraction}", loc="left", fontsize=10)
    ax.set_xticks([1.15, 1.5, 2, 3], ["1.15", "1.5", "2", "3"])
    ax.set_xlabel("Radius ratio  b / a")
    ax.grid(axis="y", alpha=.25)
    ax.spines[["right", "top"]].set_visible(False)
axes[0].set_ylabel("RMSE in number fraction")
fig.suptitle("From section counts to 3D number fraction", fontweight="bold", fontsize=14, y=.97)
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False)
fig.subplots_adjust(bottom=.24, top=.79, wspace=.15, left=.085, right=.97)
fig.savefig(here / "evidence/rmse.png", dpi=150)
