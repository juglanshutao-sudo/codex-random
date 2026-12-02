"""Optional figure reproduction. Requires Matplotlib; reads the recorded CSV and exact law."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def plot(directory, output):
    law = json.loads((directory / "law.json").read_text())
    with (directory / "survival.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    fig, ax = plt.subplots(figsize=(8.2, 4.6), layout="constrained")
    for name, color, marker in [("L", "#116c6d", "o"), ("M", "#af4d18", "s")]:
        model = [float(Fraction(p)) for p in law["books"][name]["tail_probabilities"]]
        ax.step(range(len(model)), model, where="post", label=f"{name} · exact",
                linewidth=2, color=color)
        sample = [row for row in rows if row["book"] == name]
        ax.scatter([int(r["h"]) for r in sample],
                   [int(r["unrecovered"]) / int(r["pairs"]) for r in sample],
                   marker=marker, facecolor="white", edgecolor=color, zorder=3,
                   label=f"{name} · 2,048 deletions", s=30)
    ax.axvline(4, color="#555555", linestyle=":", linewidth=1)
    ax.set_title("Recovery after one deleted bit", loc="left", fontweight="semibold")
    ax.set_xlabel("Surviving bits read after the deletion")
    ax.set_ylabel("Still out of alignment")
    ax.set_xlim(-0.25, law["horizon"] + 0.25)
    ax.set_ylim(-0.016, 0.77)
    ax.set_xticks(range(law["horizon"] + 1))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(axis="y", alpha=0.22)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, ncols=2, fontsize=9)
    fig.savefig(output, dpi=144)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    plot(args.directory, args.output)
