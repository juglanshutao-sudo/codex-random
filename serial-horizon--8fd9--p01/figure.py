"""Render the optional research figure from the archived rational-valued tables."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    evidence = Path(__file__).parent / "evidence"
    with (evidence / "gap-placement.csv").open() as src:
        gaps = list(csv.DictReader(src))
    with (evidence / "sequential.csv").open() as src:
        seq = [r for r in csv.DictReader(src) if r["n"] == "100"]

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.9), constrained_layout=True)
    axes[0].plot([int(r["first_missing"]) for r in gaps],
                 [100 * float(Fraction(r["coverage"])) for r in gaps], color="#136a75", lw=2.4)
    axes[0].set(title="One 40-label gap, eight draws", xlabel="First missing label",
                ylabel="Endpoint coverage (%)", ylim=(0, 103))
    for method, label, color, style in [("per_look", "Fixed-time intervals", "#a64631", "o-"),
                                         ("equal_spend", "Equal error spending", "#136a75", "s--")]:
        group = [r for r in seq if r["method"] == method]
        axes[1].plot([int(r["look"]) for r in group],
                     [100 * float(Fraction(r["joint_coverage"])) for r in group],
                     style, color=color, label=label, markersize=4)
    axes[1].set(title="Ten looks at a complete population", xlabel="Number of looks so far",
                ylabel="Joint coverage through this look (%)", ylim=(75, 102))
    for ax in axes:
        ax.axhline(95, linestyle=":", color="#665f53", linewidth=1, label="95% target")
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=.16)
        ax.legend(loc="lower left", frameon=False)
    fig.savefig(args.output, dpi=150)


if __name__ == "__main__":
    main()
