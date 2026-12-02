"""Render the registered effect sizes. Optional dependency: matplotlib."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm


def render(source, destination):
    with source.open(encoding="utf-8") as handle:
        cells = {(r["train_fold"], float(r["decay"]), float(r["b_low"]), float(r["b_ratio"])):
                 float(r["gain_vs_first_pct"]) for r in csv.DictReader(handle)}
    fig, axes = plt.subplots(2, 2, figsize=(8.7, 6.2), layout="constrained")
    cmap = LinearSegmentedColormap.from_list("beat", ["#882f1f", "#faf8ee", "#04644f"])
    norm = TwoSlopeNorm(0, -60, 60)
    for index, fold in enumerate(("odd", "even")):
        for column, decay in enumerate((.65, 2.)):
            ax = axes[index, column]
            grid = [[cells[fold, decay, b, ratio] for ratio in (.5, 2., 8.)]
                    for b in (.00005, .0002, .001)]
            ax.imshow(grid, norm=norm, cmap=cmap, aspect="auto")
            for y, row in enumerate(grid):
                for x, value in enumerate(row):
                    ax.text(x, y, f"{value:+.1f}%", ha="center", va="center",
                            color="white" if abs(value)>35 else "#152b2c", fontweight="bold")
            ax.set(xticks=[0, 1, 2], xticklabels=["0.5", "2", "8"],
                   yticks=[0, 1, 2], yticklabels=["0.00005", "0.0002", "0.001"],
                   title=f"Train {fold} pairs  ·  amplitude exponent {decay:g}")
            if index == 1:
                ax.set_xlabel("Upper / lower stiffness coefficient")
            if column == 0:
                ax.set_ylabel("Lower stiffness coefficient")
    fig.suptitle("Held-out beat RMS reduction against first-pair tuning\n"
                 "Positive values favor the multi-pair fit  |  lower tone 220 Hz",
                 fontsize=15, fontweight="bold")
    fig.savefig(destination, dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("conditions", type=Path)
    p.add_argument("image", type=Path)
    args = p.parse_args()
    render(args.conditions, args.image)
