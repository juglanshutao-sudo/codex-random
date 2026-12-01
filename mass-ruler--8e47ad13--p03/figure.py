"""Plot the population boundary beside its sampling experiment."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BLUE = "#1b627c"
RUST = "#ab4e28"
INK = "#20313a"


def plot(summary, target):
    with summary.open() as stream:
        rows = list(csv.DictReader(stream))
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.6))
    fig.subplots_adjust(left=.075, right=.965, bottom=.18, top=.73, wspace=.33)
    fig.patch.set_facecolor("#fbfaf5")
    fig.text(.075, .91, "When the nearest histogram changes", fontsize=24,
             fontweight="bold", color=INK)
    fig.text(.075, .83, "Unit-spaced bins   /   reference width 4   /   whole-peak shift 1",
             fontsize=11, color=INK)
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_facecolor("#fbfaf5")
        ax.tick_params(colors=INK)
        ax.grid(axis="y", color="#d9d9d0", linewidth=.7)
        ax.set_axisbelow(True)
    x = np.linspace(8, 32, 400)
    left.fill_between(x, 1/x, .25, color="#d8e7e9")
    left.plot(x, 1/x, color=BLUE, linewidth=2.5)
    left.axhline(.25, color=RUST, linestyle="--", linewidth=2)
    left.annotate("TV tie", (23,.25), (23,.262), color=RUST)
    left.text(18, .155, "W1 picks shift\nTV picks mixture", color=BLUE, fontsize=12)
    left.text(10, .03, "Both pick mixture", color=INK, fontsize=10)
    left.set(xlim=(8,32), ylim=(0,.28), xticks=(8,16,24,32), yticks=(0,.0625,.125,.1875,.25),
             yticklabels=("0","1/16","1/8","3/16","1/4"), xlabel="Remote displacement D (bins)",
             ylabel="Remote mass fraction")
    left.set_title("A   Population boundaries", loc="left", fontsize=14, fontweight="bold", pad=11)
    left.annotate("W1 tie", (27,1/27), (23,.084), color=BLUE,
                  arrowprops=dict(arrowstyle="->", color=BLUE))
    right.set_title("B   With 512 samples per histogram", loc="left", fontsize=14,
                    fontweight="bold", pad=11)
    allowed = [Fraction(1,32), Fraction(15,256), Fraction(1,16), Fraction(17,256), Fraction(1,8)]
    for metric, color, offset, marker in (("W1", BLUE,-.07,"o"),("TV",RUST,.07,"s")):
        filtered = [r for r in rows if r["metric"]==metric and int(r["distance"])==16 and int(r["n"])==512]
        by_fraction = {Fraction(r["fraction"]):r for r in filtered}
        for i, e in enumerate(allowed):
            r = by_fraction[e]
            rate = int(r["S"])/int(r["reps"])
            low, high = float(r["S_lo"]), float(r["S_hi"])
            right.errorbar(i+offset, rate, yerr=[[max(0,rate-low)], [max(0,high-rate)]],
                           fmt=marker, alpha=.96, markersize=8, color=color, capsize=3,
                           label=metric if i==0 else None)
    right.axvline(2, linestyle=":", color="#9b9b90", zorder=0)
    right.set(ylim=(-.045,1.05), xlim=(-.4,4.4), yticks=(0,.25,.5,.75,1),
              yticklabels=("0","25","50","75","100"), xticks=range(5),
              xticklabels=[str(e) for e in allowed], xlabel="Remote mass fraction at D = 16 (discrete cases)",
              ylabel="Trials choosing whole-peak shift (%)")
    right.legend(loc="upper left", frameon=False, ncol=2)
    fig.text(.075,.049,"At a population tie either empirical neighbor can win. Bars show pointwise 95% Wilson intervals.",
             fontsize=10, color=INK)
    fig.savefig(target, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(args.summary, args.output)
