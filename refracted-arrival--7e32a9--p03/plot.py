"""Render the fast-receiver slices of the preregistered experimental grid."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from experiment import DEPTH_FRACTIONS, NORMALIZED_OFFSETS, SPEED_RATIOS


def render(grid, output):
    with grid.open(encoding="utf-8", newline="") as source:
        cells = {}
        for row in csv.DictReader(source):
            slow = float(row["source_speed_mps"])
            fast = float(row["receiver_speed_mps"])
            if row["group"] != "hypothesis" or fast <= slow:
                continue
            depth = round(float(row["source_depth_m"]) / 1000, 2)
            offset = float(row["offset_m"]) / 1000
            cells[fast / slow, depth, offset] = float(row["straight_penalty_percent"])

    figure, axes = plt.subplots(2, 2, sharex=True, sharey=True, figsize=(8.8, 6.0), layout="constrained")
    figure.suptitle("Straight-ray travel-time penalty is largest at long offsets", size=14, weight="bold")
    for ax, ratio in zip(axes.flat, SPEED_RATIOS, strict=True):
        values = [[cells[ratio, depth, offset] for offset in NORMALIZED_OFFSETS] for depth in DEPTH_FRACTIONS]
        image = ax.imshow(values, cmap="viridis", vmin=0, vmax=50, origin="lower", aspect="auto")
        ax.set_title(f"Receiver/source speed ratio  {ratio:g}×", loc="left", fontsize=10)
        ax.set_xticks(range(len(NORMALIZED_OFFSETS)), [f"{v:g}" for v in NORMALIZED_OFFSETS])
        ax.set_yticks(range(len(DEPTH_FRACTIONS)), [f"{v:.2f}" for v in DEPTH_FRACTIONS])
        for depth, row in enumerate(values):
            for offset, penalty in enumerate(row):
                ax.text(offset, depth, f"{penalty:.0f}", ha="center", va="center",
                        color="white" if penalty < 26 else "#172218", fontsize=8)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(length=0)
    figure.supxlabel("Horizontal offset / total depth", fontsize=11)
    figure.supylabel("Source depth / total depth", fontsize=11)
    figure.colorbar(image, ax=axes, shrink=0.89, label="Extra travel time (%)")
    figure.savefig(output, dpi=160)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grid", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.grid, args.output)


if __name__ == "__main__":
    main()
