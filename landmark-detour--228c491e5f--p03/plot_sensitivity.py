"""Optional plot: python3 plot_sensitivity.py queries.csv output.png (matplotlib)."""
import argparse
import csv
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("queries")
parser.add_argument("output")
args = parser.parse_args()
values = defaultdict(list)
with open(args.queries, newline="") as file:
    for row in csv.DictReader(file):
        values[row["map"], row["sample"]].append(int(row["saved_scans"]))
fig, axes = plt.subplots(1, 3, sharey=True, figsize=(10.5, 4.1))
names = ["registered_crossing", "uniform", "same_outer_chamber"]
for ax, grid in zip(axes, ["25x17", "33x23", "41x29"]):
    for sample, color, label in zip(names, ["#116a72", "#cc713a", "#64748b"],
                                   ["Cross all walls", "Uniform endpoints", "Same outer chamber"]):
        counts = sorted(values["barrier-"+grid, sample])
        ax.plot(range(1, len(counts)+1), counts, label=label, color=color, linewidth=2)
    ax.set_title(grid.replace("x", " × "), loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.2)
    ax.set_xlim(1, 50)
    ax.set_xticks([1, 25, 50])
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Edge scans saved per query")
fig.supxlabel("Query rank within each workload  ·  least to most savings", y=0.13, fontsize=10)
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
fig.subplots_adjust(left=.1, right=.97, bottom=.30, top=.85, wspace=.17)
fig.savefig(args.output, dpi=150, facecolor="white")
