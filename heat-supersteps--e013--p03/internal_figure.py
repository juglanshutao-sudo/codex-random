"""Plot prefix and suffix worst-case gains for the principal stage-order experiment."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_main(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return [r for r in csv.DictReader(stream)
                if (int(r["n"]), int(r["stages"]), float(r["damping"])) == (64, 8, .001)]


def render(folder):
    gains = read_main(folder / "internal-gains.csv")
    injections = read_main(folder / "internal-replays.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.2), layout="constrained", sharey=True)
    fig.suptitle("When does a stage perturbation grow?", fontsize=16, fontweight="bold")
    captions = ["A   From cycle start to stage j", "B   From stage j to cycle end"]
    colors = {"long_first": "#c7542e", "short_first": "#13596d", "alternating": "#796f93"}
    labels = {"long_first": "Long first", "short_first": "Short first", "alternating": "Alternating"}
    for ax, key, title in zip(axes, ("prefix", "suffix"), captions):
        for order, color in colors.items():
            rows = [r for r in gains if r["order"] == order]
            ax.plot([int(r["after_stage"]) for r in rows], [float(r[key+"_gain"]) for r in rows],
                    marker="o", markersize=3, linewidth=2, color=color, label=labels[order])
        ax.set_title(title, loc="left", fontweight="bold", fontsize=11)
        ax.set_xlabel("Completed stages, j")
        ax.set_xticks(range(9))
        ax.set_yscale("log")
        ax.set_ylim(.65, 17500)
        ax.grid(axis="y", color="#d3dadd", linewidth=.65)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Maximum gain across discrete Fourier modes")
    axes[0].legend(frameon=False, fontsize=9, loc="upper right")
    peak, = [r for r in injections if r["order"] == "short_first" and int(r["after_stage"]) == 4
             and int(r["frequency"]) == 32 and float(r["epsilon"]) == 2**-16]
    x, y = 4, float(peak["measured_signed"])
    axes[1].scatter([x], [y], facecolor="none", edgecolor="black", s=70, zorder=5)
    axes[1].annotate(f"Injected checkerboard: {y:,.1f}×", (x, y), xytext=(1, 10),
                     textcoords="offset points", ha="center", fontsize=8)
    fig.savefig(folder / "internal-gains.png", dpi=145, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("results"))
    render(parser.parse_args().out)
