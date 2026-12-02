"""Render the descriptive fixed-transmission sweep. Requires matplotlib."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render(source, target):
    with Path(source).open() as stream:
        rows = [r for r in csv.DictReader(stream)
                if r["group"] == "sweep" and float(r["nominal"]) == .35]
    fig, axes = plt.subplots(2, 2, sharex=True, figsize=(8.8, 5.4), layout="constrained")
    colors = {"open": "#475569", "filtered": "#ad491b", "dual": "#096966"}
    markers = {"open": "o", "filtered": "s", "dual": "D"}
    for col, duration in enumerate((100, 1000)):
        for method in colors:
            data = [r for r in rows if r["method"] == method and int(r["duration"]) == duration]
            x = [float(r["x"]) for r in data]
            props = dict(marker=markers[method], color=colors[method], label=method, ms=4.8, lw=1.5)
            axes[0, col].plot(x, [int(r["valid"])/int(r["n"]) for r in data], **props)
            axes[1, col].plot(x, [float(r["median_are"]) for r in data], **props)
        axes[0, col].set_title(f"Total exposure {duration} τ")
        axes[0, col].set_ylim(-.05, 1.06)
        axes[1, col].set_yscale("log")
        axes[1, col].set_ylim(.015, 100)
        axes[1, col].set_xlabel("True incident flux λτ")
        for ax in axes[:, col]:
            ax.set_xscale("log")
            ax.set_xticks([.03,.5,1,1.756,4,8], ["0.03","0.5","1","1.76","4","8"])
            ax.grid(True, axis="y", alpha=.2)
            ax.axvline(1, color="#888", lw=.7, ls=":")
            ax.spines[["top","right"]].set_visible(False)
    axes[0,0].set_ylabel("Fraction estimable")
    axes[1,0].set_ylabel("Median absolute relative error\namong valid estimates")
    axes[0,0].legend(loc="lower center", ncols=3, frameon=False, fontsize=8)
    fig.suptitle("Dead-time inversion across six incident fluxes\nTransmission 0.35 · 80 seeds per cell", fontsize=13)
    fig.savefig(target, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="results/summary.csv")
    parser.add_argument("--out", default="results/regimes.png")
    args = parser.parse_args()
    render(args.source, args.out)
