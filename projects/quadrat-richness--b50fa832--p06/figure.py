"""Render the prespecified 16-plot comparison and an example of survey geometry."""
import argparse
import csv
import gzip
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from experiment import regimes
from quadrat import make_map, occupancy_counts, rng_for


def read_rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def render(directory):
    rows = read_rows(directory / "contrasts.csv")
    fig, ax = plt.subplots(figsize=(8.7, 4.8), layout="constrained")
    patterns = ["independent", "bands", "patch1", "patch3", "patch5"]
    labels = ["Independent cells", "Habitat bands", "Patch radius 1", "Patch radius 3", "Patch radius 5"]
    for margin, offset, color, marker in [("homogeneous", .13, "#086567", "o"),
                                          ("heavy", -.13, "#a34023", "s")]:
        group = {r["pattern"]: r for r in rows if r["boundary"] == "torus" and
                 r["plots"] == "16" and r["margin"] == margin}
        est, lo, hi = np.array([[float(group[p][k]) for p in patterns]
                                for k in ("difference", "lo95", "hi95")])
        ax.errorbar(est, np.arange(5) + offset, xerr=[est - lo, hi - est], color=color,
                    marker=marker, ms=6, capsize=3, lw=1.5, ls="none",
                    label="Equal occupancy" if margin == "homogeneous" else "Heavy-tailed occupancy")
    ax.set_yticks(range(5), labels)
    ax.set_ylim(-.6, 4.6)
    ax.axvline(0, color="#46545a", lw=1)
    ax.grid(axis="x", alpha=.2)
    ax.set_axisbelow(True)
    ax.spines[["right", "top", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(frameon=False, loc="lower right")
    ax.set_xlabel("Chao2 correction favored    ←    MAE difference (species)    →    Dispersed layout favored")
    ax.set_title("At 16 plots, the better intervention depends on spatial structure", loc="left",
                 fontsize=14, pad=14)
    fig.savefig(directory / "contrasts.png", dpi=150)
    plt.close(fig)

    regime = list(regimes()).index(("torus", "patch3", "heavy"))
    with gzip.open(directory / "surveys.csv.gz", "rt", newline="") as f:
        records = {r["design"]: r for r in csv.DictReader(f) if int(r["regime"]) == regime and
                   r["map_id"] == "0" and r["rep"] == "0" and r["plots"] == "16"}
    seed = int(records["nearest"]["base_seed"])
    field = make_map(32, occupancy_counts("heavy"), "patch3", "torus", rng_for(seed, 0, regime, 0))
    richness = field.sum(axis=1).reshape(32, 32)
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.6), layout="constrained")
    for ax, (design, title) in zip(axes, [("nearest", "Nearest"), ("uniform", "Uniform"),
                                          ("stratified", "Stratified")]):
        row = records[design]
        pts = np.array(list(map(int, row["sites"].split())))
        im = ax.imshow(richness, cmap="Greys", vmin=0, vmax=richness.max(), origin="lower",
                       interpolation="nearest")
        if design == "stratified":
            for line in [7.5, 15.5, 23.5]:
                ax.axhline(line, color="#63a4b2", linewidth=.7)
                ax.axvline(line, color="#63a4b2", linewidth=.7)
        ax.scatter(pts % 32, pts // 32, c="#cf4f1c", s=16, edgecolors="white", linewidths=.5)
        ax.set_title(title + " · " + row["observed"] + " species found", fontsize=11)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.colorbar(im, ax=axes, orientation="horizontal", shrink=.48, aspect=40, pad=.04,
                 label="Species present in each cell")
    fig.suptitle("Three surveys on the same patchy landscape", fontsize=14)
    fig.savefig(directory / "surveys.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence", type=Path, default=Path("evidence"))
    render(p.parse_args().evidence)
