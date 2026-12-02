"""Visualize the predeclared grid and two calibration-table distributions."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
import numpy as np

from lab import METHODS


def figure(run, output):
    design = json.loads((run/"design.json").read_text())
    if "uniform" not in design["laws"]:
        raise ValueError("false-positive plots require uniform trials; rerun with --law uniform or both")
    ns, ks = sorted(design["n"]), sorted(design["k"])
    n_for_plot = ns[len(ns) // 2]
    examples = ks[:2]
    with (run/"summary.csv").open() as f:
        rows = {(r["method"], int(r["n"]), int(r["k"])): float(r["rate"]) * 100
                for r in csv.DictReader(f) if r["law"] == "uniform"}
    fig = plt.figure(figsize=(max(10.8, 1.9 * len(ks)), max(7.8, .85 * len(ns) + 4)), constrained_layout=True)
    fig.suptitle("Uniform directions on a rounded dial", fontsize=20, x=.035, ha="left")
    top, bottom = fig.subfigures(2, 1, height_ratios=[.94, 1])
    top.suptitle(f"A   False positives   ·   % of {design['trials_per_law']:,} uniform trials", fontsize=13, x=.035, ha="left")
    norm = Normalize(0, 100)
    cmap = LinearSegmentedColormap.from_list("sea", ["#edf5ed", "#3e9a98", "#124358"])
    for ax, method, label in zip(top.subplots(1, 3), METHODS,
                                 ["Continuous reference", "Matched, conservative", "Matched, randomized"]):
        grid = [[rows[method, n, k] for k in ks] for n in ns]
        ax.imshow(grid, cmap=cmap, norm=norm, aspect="auto")
        for (i, j), val in np.ndenumerate(grid):
            ax.text(j, i, f"{val:.2f}", ha="center", va="center",
                    color="white" if val > 50 else "#113a43", weight="bold", fontsize=12)
        ax.set(xticks=range(len(ks)), xticklabels=ks, xlabel="Ticks per turn",
               yticks=range(len(ns)), yticklabels=ns, ylabel="Sample size", title=label)
        for spine in ax.spines.values():
            spine.set_visible(False)
    bottom.suptitle(f"B   Calibration distributions   ·   {design['calibration_per_null']:,} scores per curve, n = {n_for_plot}",
                    fontsize=13, x=.035, ha="left")
    for ax, k in zip(bottom.subplots(1, len(examples), squeeze=False)[0], examples):
        with np.load(run/f"n{n_for_plot}-k{k}.npz") as raw:
            for key, scale, label, color in [("continuous_null", 1, "Continuous", "#bb531e"),
                                              ("rounded_null", k**2, "Same ticks", "#147b79")]:
                x = raw[key] / scale
                values, counts = np.unique(x, return_counts=True)
                y = np.cumsum(counts)/len(x)
                ax.step(np.r_[0, values], np.r_[0, y], where="post", label=label, color=color, lw=2)
        ax.axhline(.95, color="#858585", linestyle="--", linewidth=.9)
        ax.set(ylim=(-.025, 1.025), xlabel="Squared spacing sum (turn²)",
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
    try:
        figure(args.run, args.out)
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
