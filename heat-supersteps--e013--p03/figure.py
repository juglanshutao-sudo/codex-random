"""Render the two numerical findings from saved CSV files."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def load(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def render(folder):
    matches = [r for r in load(folder / "matched.csv") if int(r["n"]) == 128]
    stages = [r for r in load(folder / "stages.csv")
              if int(r["n"]) == 64 and r["method"] == "STS" and int(r["stages"]) == 8]
    colors = ["#13596d", "#c7542e", "#757092"]
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.labelcolor": "#283a40", "text.color": "#1c3037",
                         "axes.titleweight": "bold", "axes.axisbelow": True})
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.3, 4.7), layout="constrained")
    fig.suptitle("The cost of advancing a periodic heat field", fontsize=18, fontweight="bold")
    positions = np.array([0, 1, 2, 3.6, 4.6, 5.6])
    for i, (tol, mark) in enumerate(((0.01, "o"), (0.0001, "s"))):
        values = [float(r["ratio"]) for r in matches if float(r["tolerance"]) == tol]
        a.scatter(positions+(-0.08 if i == 0 else 0.08), values, s=49, marker=mark,
                  color=colors[i], label=f"Tolerance {tol:g}", zorder=4)
    a.axhline(1, linestyle="--", color="#555f63", linewidth=1)
    a.axvline(2.8, color="#c9d3d5", linewidth=1)
    a.set_yscale("log", base=2)
    a.set_yticks([0.5, 1, 2, 4, 8], ["0.5", "1", "2", "4", "8"])
    a.set_ylim(0.35, 9)
    a.set_xticks(positions, ["Low", "High", "Mixed"]*2)
    groups = a.secondary_xaxis("bottom")
    groups.spines["bottom"].set_visible(False)
    groups.set_xticks([1, 4.6], ["Fixed T = 0.008", "Early T = 8h"])
    groups.tick_params(axis="x", length=0, pad=23)
    a.set_ylabel("Euler calls / STS calls")
    a.set_title("A   Cost at matched tolerances   ·   N = 128", loc="left", fontsize=12)
    a.legend(loc="upper right", frameon=False, fontsize=9)
    for i, damp in enumerate((0.001, 0.02, 0.08)):
        series = [r for r in stages if float(r["damping"]) == damp and r["order"] == "long_first"]
        b.plot([int(r["stage"]) for r in series], [float(r["max_gain"]) for r in series],
               "o-", markersize=3.5, color=colors[i], label=f"Long first, ν = {damp:g}")
    series = [r for r in stages if float(r["damping"]) == 0.001 and r["order"] == "short_first"]
    b.plot([int(r["stage"]) for r in series], [float(r["max_gain"]) for r in series],
           "k--", label="Short first, all three ν")
    b.set_yscale("log")
    b.set_ylim(0.65, 12200)
    b.set_xticks(range(9))
    b.set_xlabel("Completed stages in one unscaled cycle")
    b.set_ylabel("Largest prefix gain over Fourier modes")
    b.set_title("B   Within-cycle gain   ·   N = 64, s = 8", loc="left", fontsize=12)
    b.legend(loc="upper right", frameon=False, fontsize=8)
    for axis in (a, b):
        axis.grid(axis="y", color="#d3dadd", linewidth=0.65)
    fig.savefig(folder / "findings.png", dpi=145, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("results"))
    render(parser.parse_args().out)
