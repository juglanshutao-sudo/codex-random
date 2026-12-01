"""Render the exploratory scientific figure from decompose.py summary CSV."""
import argparse
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary")
    parser.add_argument("output")
    args = parser.parse_args()
    with open(args.summary, newline="", encoding="utf-8") as source:
        data = {(r["scenario"],r["n_fit"],r["method"]):r for r in csv.DictReader(source)}
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.4), sharey=True)
    colors = ["#205d76", "#e1a04d"]
    methods = ("identity","bins","pav")
    for ax, scene in zip(axes, ("stable","folded")):
        for i, method in enumerate(methods):
            row = data[scene, "1024", method]
            cal, lost = (float(row[k]) for k in ("reliability","lost_resolution"))
            ax.bar(i, cal, width=.65, color=colors[0])
            ax.bar(i, lost, width=.65, bottom=cal, color=colors[1])
            ax.text(i, cal+lost+.002, f"{cal+lost:.4f}", ha="center", fontsize=9)
        if scene == "folded":
            floor = float(row["monotone_floor"])
            ax.axhline(floor, linestyle=":", linewidth=1.1, color="#333333")
            ax.text(-.37, floor+.002, "Monotone minimum", fontsize=8,
                    bbox=dict(facecolor="white", edgecolor="none", pad=1.0))
        ax.set_xticks(range(3), ["Identity","8 bins","PAV"])
        ax.set_title("Stable monotone law" if scene=="stable" else "Middle ranks reversed")
        ax.spines[["right","top"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dddddd", linewidth=.6)
    axes[0].set_ylim(0,.12)
    axes[0].set_ylabel("Population Brier regret")
    fig.subplots_adjust(top=.76,bottom=.22,wspace=.16,left=.10,right=.98)
    fig.suptitle("Where probability forecast errors come from", fontsize=16, y=.98)
    fig.text(.5,.86,"1,024 calibration labels per fit  |  Mean over 32 paired seeds",
             ha="center",fontsize=10)
    fig.legend(handles=[Patch(color=colors[0],label="Squared reliability error"),
                        Patch(color=colors[1],label="Lost resolution")],
               loc="lower center", bbox_to_anchor=(.5,.015),ncol=2,frameon=False)
    fig.savefig(args.output, dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    main()
