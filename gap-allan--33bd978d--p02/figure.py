"""Plot the registered result and two distinct ways a stability estimate can fail."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def draw(directory):
    with (directory/"summary.csv").open() as f:
        data = list(csv.DictReader(f))
    def curve(noise, loss, method, column):
        subset = [r for r in data if (r["noise"], r["loss"], r["method"]) == (noise, loss, method)]
        return [int(r["tau_s"]) for r in subset], [float(r[column]) if r[column] else np.nan for r in subset]

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "svg.hashsalt": "gap-allan-33bd978d"})
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.3))
    fig.subplots_adjust(left=.07, right=.985, bottom=.22, top=.74, wspace=.35)
    fig.suptitle("What a missing clock reading changes", x=.07, y=.98, ha="left",
                 fontsize=20, fontweight="bold", color="#172631")
    fig.text(.07,.86,"Matched complete records supply the reference. All scenarios lose 25% of frequency gates.",
             color="#46545e")
    styles = [
        ("contiguous", "Contiguous", "#006b72", "o"),
        ("hold", "Forward-fill", "#b65525", "s"),
        ("compress", "Compress time", "#6552a2", "^"),
    ]
    def ratio_panel(ax, noise, loss, title):
        ax.axhline(1, color="#a8b1b5", linewidth=1, linestyle="--")
        for method, label, color, marker in styles:
            t, v = curve(noise, loss, method, "ratio_median")
            ax.plot(t, v, label=label, color=color, marker=marker, ms=4, lw=1.8)
        ax.set(title=title, ylabel="Median estimate / reference")
    ratio_panel(axes[0], "white", "block", "White noise · block outages")
    ratio_panel(axes[1], "burst", "informative", "Outages during noisy episodes")
    ax = axes[2]
    for loss, label, color in [("block","Block outages","#006b72"),("scatter","Scattered losses","#b65525")]:
        t, v = curve("white", loss, "contiguous", "available")
        _, n = curve("white", loss, "contiguous", "records")
        ax.plot(t, 100*np.array(v)/np.array(n), color=color, label=label, marker="o", ms=4)
    ax.set(title="Can a contiguous estimate exist?", ylabel="Records with ≥1 valid pair (%)",
           ylim=(-4,106), yticks=[0,25,50,75,100])
    for axis in axes:
        axis.set_xscale("log", base=2)
        axis.set_xticks([1,4,16,64,128],["1","4","16","64","128"])
        axis.set_xlabel("Averaging time τ (seconds)")
        axis.tick_params(length=3)
        axis.grid(axis="y", color="#d8dfe0", lw=.5)
    axes[0].legend(frameon=False, fontsize=8)
    axes[2].legend(frameon=False, fontsize=8, loc="lower left")
    fig.text(.07,.05,"Ratios summarize only records with an estimate. Pair counts and replicate percentiles are in summary.csv.",
             color="#46545e", fontsize=9)
    fig.savefig(directory/"findings.png", dpi=160, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path("evidence"))
    draw(parser.parse_args().directory)
