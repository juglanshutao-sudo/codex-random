"""Render condition-wise bias and error from the published summary table."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from unseen_mass import FAMILIES

COLORS = {"good_turing": "#b94225", "block_gt": "#128468", "holdout": "#315ab0"}
LABELS = {"good_turing": "Good–Turing", "block_gt": "Known-block GT", "holdout": "Independent holdout"}


def render(source, destination):
    with source.open(encoding="utf-8", newline="") as f:
        data = {(r["family"], int(r["n"]), int(r["block"]), r["method"]): r
                for r in csv.DictReader(f)}
    fig, panels = plt.subplots(2, 2, figsize=(10, 7), sharex=True)
    for col, b in enumerate((1, 4)):
        for line, metric in enumerate(("bias", "mae")):
            ax = panels[line, col]
            ax.grid(axis="y", color="#d6dbe1", linewidth=0.7)
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
            methods = ("good_turing", "holdout") if b == 1 else tuple(COLORS)
            for family_idx, family in enumerate(FAMILIES):
                for method_idx, method in enumerate(methods):
                    positions = [family_idx*3 + offset + .08*method_idx for offset in (0, 1)]
                    records = [data[family, n, b, method] for n in (128, 512)]
                    ys = [float(r[metric]) for r in records]
                    yerr = [2*float(r["bias_mcse"]) for r in records] if metric == "bias" else None
                    label = LABELS[method] if family_idx == 0 else None
                    ax.errorbar(positions, ys, yerr=yerr, color=COLORS[method], marker="o",
                                markersize=4, capsize=2, linewidth=1.3, label=label)
            ax.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
            if line == 0:
                ax.axhline(0, color="#677180", linewidth=.8)
                ax.set_title("Independent observations" if b == 1 else "Four copies per draw")
            if col == 0:
                ax.set_ylabel("Mean signed error" if metric == "bias" else "Mean absolute error")
            if line == 1:
                ax.set_xticks([.55+3*i for i in range(4)], ["Uniform", "Half-head", "Zipf", "Staircase"])
    handles, labels = panels[0, 1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(.5, .89), ncol=3, frameon=False)
    fig.suptitle("Estimating the probability mass of unseen labels", x=.08, ha="left", fontsize=17)
    fig.text(.08, .91, "Each segment runs from 128 to 512 training rows. Bars show ±2 Monte Carlo SE on bias.")
    fig.text(.08, .025, "512 replicates per condition. Left column: known-block GT equals Good–Turing. "
             "Y-axis scales vary by panel.", fontsize=9)
    fig.subplots_adjust(top=.81, bottom=.11, hspace=.24, wspace=.21, left=.09, right=.98)
    fig.savefig(destination, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    render(args.source, args.destination)
