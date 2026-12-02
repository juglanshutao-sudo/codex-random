"""Optional rendering of the saved CSVs. Requires Matplotlib."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def number(x):
    return float(Fraction(x))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory containing cycles.csv")
    directory = parser.parse_args().directory
    with (directory / "cycles.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.5), layout="constrained")
    for ax, col, title in zip(axes, ("mass", "variance"), ("Integrated mass", "Width-weighted variance")):
        for method, color, label in (("overlap", "#007669", "Overlap"), ("centers", "#ac4525", "Centers")):
            subset = [r for r in rows if r["method"] == method]
            ax.plot([int(r["half_step"])/2 for r in subset], [number(r[col]) for r in subset],
                    color=color, linewidth=2, marker="." if method=="overlap" else None, label=label)
        ax.set(title=title, xlabel="Round trips  (half steps shown)", xlim=(0,12))
        ax.set_xticks(range(0,13,2))
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=.25)
    axes[0].legend(frameon=False, loc="lower left")
    fig.suptitle("Repeated transfer of a unit-height box  ·  8 ⇄ 9 cells", fontweight="bold")
    fig.savefig(directory / "cycles.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
