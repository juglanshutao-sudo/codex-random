"""Render the registered output. Optional dependency: Matplotlib 3.10.8."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("png", type=Path)
    args = parser.parse_args()
    data = json.loads(args.summary.read_text())
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.2, 4.7), layout="constrained")
    fig.suptitle("When does a learned low-score correction travel?", fontsize=16, fontweight="semibold")
    colors = ("#136f63", "#5e6873", "#aa483e")
    for (name, group), y, color in zip(data["regimes"].items(), (2, 1, 0), colors):
        g = group["gain"]
        left.errorbar(g["mean"], y, xerr=[[g["mean"]-g["lo95"]], [g["hi95"]-g["mean"]]],
                      color=color, marker="o", markersize=7, capsize=5, linewidth=2)
    left.set_yticks([0, 1, 2], ["Sign reversal", "Independent", "Stable"])
    left.set_ylim(-.55, 2.55)
    left.set_xlim(-.031, .012)
    left.axvline(0, color="#60666c", linestyle="--", linewidth=1)
    left.set_title("Held-out gain and paired 95% interval", loc="left", fontsize=11)
    left.set_xlabel("Independent NLL − corrected NLL (nats/match)")
    left.grid(axis="x", color="#c8d0d1", alpha=.4)

    x = [-.20, .12]
    for point, style, color in zip(data["sensitivity"], (":", "-.", "--", "-"),
                                  ("#8c4c2b", "#75649c", "#3b7292", "#136f63")):
        y = [point["intercept"] + point["slope"]*v for v in x]
        right.plot(x, y, style, label=f"{point['train']:,} matches", color=color, lw=2)
        root = point["interior_break_even"]
        if root is not None:
            right.plot(root, 0, "o", color=color, ms=4)
    right.axhline(0, lw=.9, color="#60666c")
    right.set_xlabel("True dependence in future matches (ρ)")
    right.set_ylabel("Expected log gain (nats/match)")
    right.set_title("Break-even after training under ρ = −0.16", loc="left", fontsize=11)
    right.legend(fontsize=8, loc="upper right", frameon=False, title="Training history", title_fontsize=8)
    right.yaxis.set_major_locator(MaxNLocator(6))
    for axis in (left, right):
        axis.spines[["right", "top"]].set_visible(False)
        axis.tick_params(labelsize=9)
    fig.savefig(args.png, dpi=145, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
