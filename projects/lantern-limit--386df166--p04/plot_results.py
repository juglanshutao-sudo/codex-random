"""Render the published figure from the two final CSV tables (matplotlib)."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "evidence"


def table(name):
    with (DATA/name).open() as stream:
        return list(csv.DictReader(stream))


def plot():
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), constrained_layout=True)
    colors = ("#216769", "#995716", "#7C496C")
    regimes = table("regimes-final.csv")
    for k, label, color in zip((1,2,3), ("m = n", "m = n²", "m = n³"), colors):
        rows = [r for r in regimes if int(r["m"]) == int(r["n"])**k]
        axes[0].plot([int(r["n"]) for r in rows], [float(r["area_ratio"]) for r in rows],
                     marker="o", color=color, label=label)
    axes[0].set(title="Raw area by refinement path", ylabel="Triangle area / cylinder area",
                yscale="log")
    tilts = table("tilts.csv")
    series = [("coupled", "+1deg", "Face-correlated +1°"),
              ("coupled", "1/n_rad", "Face-correlated 1/n rad"),
              ("coupled", "1/n^2_rad", "Face-correlated 1/n² rad"),
              ("global", "+1deg", "Common axial +1°")]
    for (mode,schedule,label), color in zip(series, (*colors,"#37679B")):
        rows = [r for r in tilts if float(r["shift"]) == .5 and int(r["m"]) == int(r["n"])**3
                and r["mode"] == mode and r["schedule"] == schedule]
        axes[1].plot([int(r["n"]) for r in rows],[float(r["signed_ratio"]) for r in rows],
                     marker="o", color=color, label=label)
    axes[1].set(title="Perturbed projection on m = n³", ylabel="Signed projected area / cylinder area",
                yscale="log")
    for ax in axes:
        ax.axhline(1, color="#52585D", linestyle=":", linewidth=1, zorder=0)
        ax.set(xscale="log", xlabel="Vertices per ring (n)")
        ax.set_xticks((8,16,32,64,128,256), labels=("8","16","32","64","128","256"))
        ax.grid(True, which="major", alpha=.19)
        ax.legend(frameon=False, fontsize=8)
    fig.savefig(DATA/"lantern-limits.png", dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    plot()
