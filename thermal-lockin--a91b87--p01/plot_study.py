"""Plot benchmark results from the summary CSV."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    folder = parser.parse_args().directory
    with (folder / "summary.csv").open() as f:
        rows = list(csv.DictReader(f))
    methods = [("amplitude", "Log amplitude", "#007566", "o"),
               ("phase", "Phase, first cycle", "#cc590c", "s"),
               ("guided_phase", "Phase, guided branch", "#5145ad", "^"),
               ("sample_range", "Sample range", "#586573", "D")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.3), sharey=True, layout="constrained")
    for ax, noise in zip(axes, [.15, .6]):
        for name, label, color, marker in methods:
            series = [r for r in rows if r["case"] == "sweep" and float(r["noise_K"]) == noise
                      and r["samples_per_cycle"] == "24" and r["method"] == name]
            ax.plot([float(r["q"]) for r in series],
                    [100 * int(r["within_15pct"]) / int(r["trials"]) for r in series],
                    marker=marker, markersize=5, label=label, color=color, lw=1.6,
                    linestyle="--" if name == "guided_phase" else "-")
        ax.axvline(6.283185, linestyle=":", color="#5d6266", lw=1)
        ax.text(6.2, 52, "one cycle", rotation=90, va="center", ha="right", color="#5d6266")
        ax.set(xlabel="Probe spacing / damping depth", title=f"Temperature noise σ = {noise:g} K",
               ylim=(-4, 105))
        ax.grid(axis="y", alpha=.25)
    axes[0].set_ylabel("Trials within 15% of true diffusivity (%)")
    axes[0].legend(loc="lower left", fontsize=8)
    fig.suptitle("Two-depth inversion across probe spacings · 64 trials per point")
    fig.savefig(folder / "spacing.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
