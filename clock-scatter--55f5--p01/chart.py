"""Render the descriptive figure from a generated summary. Requires Matplotlib."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(source, output):
    with source.open(newline="", encoding="utf-8") as stream:
        rows = {(r["model"], int(r["m"]), r["method"]): r for r in csv.DictReader(stream)}
    scales = sorted({m for _, m, _ in rows})
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.7), layout="constrained")
    for model, name, color, marker in (("white", "White FM", "#126e72", "o"),
                                        ("walk", "Random-walk FM", "#944516", "s")):
        ratios = [float(rows[model, m, "overlap"]["estimator_variance"]) /
                  float(rows[model, m, "aligned"]["estimator_variance"]) for m in scales]
        axes[0].plot(scales, ratios, marker=marker, color=color, label=name)
    axes[0].axhline(1, ls="--", lw=1, c="#666666")
    axes[0].set(title="Variation across 512 realizations", ylabel="Estimator variance ratio (overlap / aligned)")
    for method, name, color, marker in (("overlap", "Overlapping", "#126e72", "o"),
                                         ("aligned", "Aligned", "#944516", "s")):
        pairs = [int(rows["gaps", m, method]["min_pairs"]) for m in scales]
        axes[1].plot(scales, pairs, marker=marker, label=name, color=color)
    axes[1].set(title="Window support with five periodic gaps", ylabel="Usable terms per trace")
    for ax in axes:
        ax.set_xscale("log", base=2)
        ax.set_xticks(scales, labels=scales)
        ax.set_xlabel("Averaging time (s)")
        ax.grid(color="#ddd", lw=0.6, axis="y")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False)
    fig.savefig(output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(args.summary, args.output)
