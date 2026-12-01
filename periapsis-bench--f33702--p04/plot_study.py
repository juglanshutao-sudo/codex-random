"""Optional plot regeneration. Input is the exported confirmatory grid."""
import csv
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
import numpy as np


def plot(folder):
    with (folder / "runs.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["group"] == "grid"]
    ks = sorted({int(r["k"]) for r in rows})
    qs = sorted({float(r["q"]) for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), layout="constrained")
    fig.suptitle("Near periapsis on a fixed Kepler ellipse", fontsize=17, weight="bold")
    ax, right = axes
    for method, color, marker in [("mean", "#216363","o"), ("cubic","#a33b1f","s"), ("bisect","#596381","^")]:
        medians = [np.median([int(r["evaluations"]) for r in rows if int(r["k"]) == k and r["method"] == method]) for k in ks]
        ax.plot(range(len(ks)), medians, marker=marker, label=method, color=color, linewidth=2)
    ax.set(xticks=range(len(ks)), xticklabels=ks, xlabel="k  in  1 − e = 2⁻ᵏ", ylabel="Median residual evaluations across q",
           title="A   Work per eccentricity")
    ax.legend(frameon=False)
    ax.spines[['right','top']].set_visible(False)
    ax.grid(axis='y', alpha=.2)
    data = np.zeros((len(qs),len(ks)))
    for r in rows:
        if r["method"] == "loose":
            data[qs.index(float(r["q"])),ks.index(int(r["k"]))]=float(r["angle_error"])
    colors = ListedColormap(["#ecefe9","#c3d5c5","#63a190","#ebac65","#bb5235","#752a2a"])
    bounds=[0,1e-12,1e-6,.001,.1,1,3.15]
    im=right.imshow(data,origin='lower',aspect='auto',cmap=colors,norm=BoundaryNorm(bounds,colors.N))
    right.set(xticks=range(len(ks)), xticklabels=ks, yticks=range(len(qs)),yticklabels=[f"{q:g}" for q in qs],
              xlabel="k  in  1 − e = 2⁻ᵏ",ylabel="q  in  M = q (1 − e)³ᐟ²",
              title="B   True-anomaly error with residual tolerance 10⁻¹⁴")
    bar=fig.colorbar(im,ax=right,orientation='horizontal',shrink=.98,pad=.08)
    bar.set_ticks(bounds,labels=["0","10⁻¹²","10⁻⁶","0.001","0.1","1","π"])
    bar.set_label("Absolute wrapped angle error (rad)")
    fig.savefig(folder/"periapsis.png",dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1] if len(sys.argv)>1 else "evidence"))
