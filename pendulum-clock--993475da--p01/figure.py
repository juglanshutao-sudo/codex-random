"""Plot the registered sweep from its CSV output."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"euler": "#26796c", "verlet": "#25548a", "rk4": "#b64925"}
NAMES = {"euler": "Symplectic Euler", "verlet": "Velocity Verlet", "rk4": "Classical RK4"}


def draw(source, destination):
    with source.open() as f:
        data = list(csv.DictReader(f))
    figure, axes = plt.subplots(2, 2, figsize=(9, 6.3), layout="constrained")
    for col, amplitude in enumerate(("0.3", "3.12")):
        axes[0, col].set_title(f"Release angle {amplitude} rad", loc="left", weight="bold")
        for method, marker in zip(NAMES, ("^", "o", "s")):
            rows = sorted((r for r in data if r["amplitude"] == amplitude and r["method"] == method),
                          key=lambda r: int(r["calls_per_period"]))
            for ax, quantity in zip(axes[:, col], ("max_rel_energy_error", "common_phase_error_cycles")):
                points = [r for r in rows if quantity == "max_rel_energy_error"
                          or (r["crossed_barrier"] == "False" and int(r["common_crossing_ordinal"]) >= 6)]
                ax.plot([int(r["calls_per_period"]) for r in points],
                        [abs(float(r[quantity])) for r in points], color=COLORS[method], marker=marker,
                        label=NAMES[method], lw=1.8, markersize=6)
        axes[1, col].set_xlabel("Force evaluations per exact period")
    for row in axes:
        for ax in row:
            ax.set_xscale("log", base=2)
            ax.set_xticks([32, 64, 128, 256], ["32", "64", "128", "256"])
            ax.set_xlim(28, 288)
            ax.set_yscale("log")
            ax.grid(axis="y", alpha=0.23)
            ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].set_ylabel("Peak relative energy error")
    axes[1, 0].set_ylabel("Absolute crossing error (cycles)")
    axes[0, 0].legend(fontsize=8, frameon=False)
    figure.savefig(destination, dpi=160, bbox_inches="tight")
    plt.close(figure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    draw(args.source, args.destination)
