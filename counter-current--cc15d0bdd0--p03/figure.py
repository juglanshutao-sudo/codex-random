"""Optional publication figure. Requires Matplotlib 3.10; reads the archived raw data."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator

from study import read


def render(folder):
    with (folder / "paired.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    tiny = read(folder / "exhaustive.json")
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.2, 4.35))
    fig.subplots_adjust(left=.10, right=.985, bottom=.25, top=.73, wspace=.38)
    fig.text(.06, .93, "The order of the same observations changes the answer",
             fontsize=17, weight="bold", color="#202327")
    fig.text(.06, .85, "Resident candidates with upper bound above cutoff  •  insertion-only streams",
             fontsize=10, color="#475258")
    colors = ["#005e68", "#b54326"]
    for algo, color, marker in zip(("SpaceSaving", "Misra-Gries"), colors, ("o", "s")):
        values = []
        for order in ("hot-first", "hot-last"):
            row = next(r for r in rows if r["slots"] == "8" and r["algorithm"] == algo
                       and r["order"] == order and r["policy"] == "possible")
            values.append(int(row["fp"]))
        left.plot((0, 1), values, color=color, marker=marker, lw=2.5, ms=8, label=algo)
    left.set(xlim=(-.2, 1.2), ylim=(0, 8), ylabel="False positive keys",
             xticks=[0, 1], xticklabels=["Heavy blocks first", "Heavy blocks last"])
    left.set_title("2,000 events   /   8 slots", loc="left", fontsize=12, pad=12)
    for i, (algo, color) in enumerate(zip(("SpaceSaving", "Misra-Gries"), colors)):
        bars = [sum(row["count"] for row in tiny["outcomes"] if row["algorithm"] == algo
                    and row["policy"] == "possible" and len(row["fn"]) == misses)
                / tiny["distinct_orders"] * 100 for misses in range(3)]
        xs = [j + (i - .5) * .4 for j in range(3)]
        right.bar(xs, bars, width=.36, color=color)
        for x, value in zip(xs, bars):
            right.text(x, value + 2, f"{value:.0f}%", ha="center", fontsize=8)
    right.set(xticks=[0, 1, 2], xlabel="True heavy keys missed", ylabel="Permutations (%)", ylim=(0, 85))
    right.set_title("All 12,600 orders   /   2 slots", loc="left", fontsize=12, pad=12)
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=.2)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    fig.legend(*left.get_legend_handles_labels(), loc="lower left", bbox_to_anchor=(.05, .005),
               ncol=2, frameon=False)
    fig.savefig(folder / "order-effects.png", dpi=140, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", nargs="?", type=Path, default=Path("evidence"))
    render(parser.parse_args().folder)
