"""Visualize the predeclared grid and two calibration-table distributions."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
import numpy as np

from lab import METHODS


def figure(run, output):
    with (run/"summary.csv").open() as f:
        rows = {(r["method"], int(r["n"]), int(r["k"])): float(r["rate"]) * 100
                for r in csv.DictReader(f) if r["law"] == "uniform"}
    fig = plt.figure(figsize=(10.8, 7.8), constrained_layout=True)
    fig.suptitle("Uniform directions on a rounded dial", fontsize=20, x=.035, ha="left")
    top, bottom = fig.subfigures(2, 1, height_ratios=[.94, 1])
    top.suptitle("A   False positives   ·   % of 4,000 uniform trials", fontsize=13, x=.035, ha="left")
    norm = Normalize(0, 100)
    cmap = LinearSegmentedColormap.from_list("sea", ["#edf5ed", "#3e9a98", "#124358"])
    for ax, method, label in zip(top.subplots(1, 3), METHODS,
                                 ["Continuous reference", "Matched, conservative", "Matched, randomized"]):
        grid = [[rows[method, n, k] for k in (8, 36, 360)] for n in (12, 48, 96)]
        ax.imshow(grid, cmap=cmap, norm=norm, aspect="auto")
        for (i, j), val in np.ndenumerate(grid):
            ax.text(j, i, f"{val:.2f}", ha="center", va="center",
                    color="white" if val > 50 else "#113a43", weight="bold", fontsize=12)
        ax.set(xticks=range(3), xticklabels=["8", "36", "360"], xlabel="Ticks per turn",
               yticks=range(3), yticklabels=["12", "48", "96"], ylabel="Sample size", title=label)
        for spine in ax.spines.values():
            spine.set_visible(False)
    bottom.suptitle("B   Calibration distributions   ·   10,000 scores per curve, n = 48",
                    fontsize=13, x=.035, ha="left")
    for ax, k in zip(bottom.subplots(1, 2), (8, 36)):
        with np.load(run/f"n48-k{k}.npz") as raw:
            for key, scale, label, color in [("continuous_null", 1, "Continuous", "#bb531e"),
                                              ("rounded_null", k**2, "Same ticks", "#147b79")]:
                x = raw[key] / scale
                values, counts = np.unique(x, return_counts=True)
                y = np.cumsum(counts)/len(x)
                ax.step(np.r_[0, values], np.r_[0, y], where="post", label=label, color=color, lw=2)
        ax.axhline(.95, color="#858585", linestyle="--", linewidth=.9)
        ax.set(xlim=(.018, .175 if k == 8 else .11), ylim=(-.025, 1.025), xlabel="Squared spacing sum (turn²)",
               ylabel="Cumulative fraction", title=f"{k} ticks per turn  ·  {360/k:g}°")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(loc="lower right", frameon=False)
    fig.savefig(output, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    figure(args.run, args.out)
