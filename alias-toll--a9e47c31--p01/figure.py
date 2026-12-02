"""Optional regeneration of the published figure (matplotlib required)."""
import argparse
import csv
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(pairs, output):
    with pairs.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    fig, panels = plt.subplots(1, 2, figsize=(10.4, 4.3), sharey=True, layout="constrained")
    for panel, n in zip(panels, (4096, 4093)):
        observations = [r for r in rows if int(r["n"]) == n]
        grid = sorted({int(r["draws"]) for r in observations})
        medians = []
        for draws in grid:
            counts = [float(r["cdf_ns"]) / float(r["alias_ns"])
                      for r in observations if int(r["draws"]) == draws]
            panel.scatter([draws / 1000] * len(counts), counts, s=18, color="#437d95",
                          alpha=.56, linewidths=0)
            medians.append(median(counts))
        panel.plot([x / 1000 for x in grid], medians, marker="D", markersize=4,
                   color="#173847", linewidth=1.4, label="Median of seven pairs")
        panel.axhline(1, linestyle="--", color="#a55732", linewidth=1, label="Equal time")
        panel.set_title(f"{n:,} categories", loc="left", fontweight="bold")
        panel.set_xlabel("Draws per weight-table rebuild (thousands)")
        panel.set_xticks((8, 12, 16, 20, 24, 28, 32))
        panel.grid(axis="y", color="#d7dddf", linewidth=.6)
        panel.spines[["top", "right"]].set_visible(False)
    panels[0].set_ylabel("CPU time ratio  ·  cumulative / alias")
    panels[1].legend(loc="upper right", frameon=False, fontsize=9)
    fig.suptitle("When does rebuilding an alias table pay off?", fontsize=16, fontweight="bold")
    fig.savefig(output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(args.pairs, args.output)
