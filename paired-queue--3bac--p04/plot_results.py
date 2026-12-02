"""Optional figure for a completed run. Tested with matplotlib 3.10.8."""
import argparse
import json
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("png", type=Path)
    args = parser.parse_args()
    rows = json.loads(args.summary.read_text())
    selected = [(name, d) for name, d in rows.items()
                if d["ratio_ci95"] and min(d["ratio_ci95"]) > 0 and d["variance_ratio"]]
    if not selected:
        parser.exit(2, "no positive variance-ratio intervals available to plot\n")
    names, centers, lows, highs = [], [], [], []
    for name, row in selected:
        names.append(name)
        centers.append(row["variance_ratio"])
        lo, hi = row["ratio_ci95"]
        lows.append(lo)
        highs.append(hi)
    fig, ax = plt.subplots(figsize=(7.4, 3.6), layout="constrained")
    positions = list(range(len(names)))
    ax.hlines(positions, lows, highs, color="#174963", linewidth=2.8)
    ax.scatter(centers, positions, s=50, color="#006d77", zorder=3)
    ax.axvline(1.0, color="#966044", linestyle="--", linewidth=1.4, label="Equal variance")
    ax.set_yticks(positions, labels=names)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlabel("Variance of independent differences / variance of common differences")
    ax.set_title("Precision gained by coupling queue inputs", loc="left", weight="bold")
    ax.legend(loc="lower right", frameon=False)
    lo, hi = ax.get_xlim()
    ticks = [v for v in (.125, .25, .5, 1, 1.5, 2, 3, 4, 6, 8, 12, 16) if lo < v < hi]
    if len(ticks) >= 2:
        ax.set_xticks(ticks)
        ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.tick_params(which="minor", bottom=False, labelbottom=False)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", color="#ccd7da", alpha=.45)
    fig.savefig(args.png, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
