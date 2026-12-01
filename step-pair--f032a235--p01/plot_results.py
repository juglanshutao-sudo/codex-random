"""Draw the study plate from exported observations (Matplotlib 3.10.8 used here)."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.ticker import MultipleLocator


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path)
    args = parser.parse_args()
    rows = read(args.data/"grid.csv")
    paths = read(args.data/"witness_trajectories.csv")
    fig = plt.figure(figsize=(11, 5.65), layout="constrained")
    gs = fig.add_gridspec(2, 2, width_ratios=[1.03, 1], hspace=.09, wspace=.08)
    field = fig.add_subplot(gs[:, 0])
    top, bottom = fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 1])
    colors = LinearSegmentedColormap.from_list("growth", ["#ecf2ee", "#a2c6ad", "#339579", "#075844"])
    xy = np.array([[float(r["u"]), float(r["w"]), float(r["g_cycle"])] for r in rows])
    data = xy[:, 2].reshape(39, 39).T
    raster = field.imshow(data, origin="lower", extent=(.025,1.975,.025,1.975),
                          interpolation="nearest", cmap=colors, norm=Normalize(0, data.max()))
    t = np.linspace(np.sqrt(5)-1, 2, 501)
    w = 4/t-t
    field.plot(t, w, color="#2b403c", lw=1)
    field.plot(w, t, color="#2b403c", lw=1, label="Exact band edge")
    field.scatter([.8], [1.9], s=62, marker="*", color="#b73620", label="Energy example", zorder=4)
    field.scatter([np.sqrt(2)], [np.sqrt(2)], s=25, marker="o", facecolor="white",
                  edgecolor="#2b403c", label="Scalar edge", zorder=4)
    field.set(xlim=(0,2), ylim=(0,2), xlabel=r"First step  $u=\omega h_1$",
              ylabel=r"Second step  $w=\omega h_2$")
    field.legend(loc="lower left", frameon=True, fontsize=8)
    field.set_title("Period-two stability", loc="left", weight="bold")
    fig.colorbar(raster, ax=field, location="bottom", shrink=.88, pad=.08,
                 label="Log spectral radius per two-step period")
    styles = {"alternate": ("Alternating 0.8 / 1.9", "#b73620", "-"),
              "fixed_mean": ("Fixed 1.35", "#14745e", "-"),
              "fixed_first": ("Fixed 0.8", "#6859a0", "-."),
              "fixed_second": ("Fixed 1.9", "#477aa6", ":"),
              "continuous": ("Continuous", "#364145", "--")}
    for scheme, (label, color, ls) in styles.items():
        sample = [r for r in paths if r["scheme"] == scheme and float(r["time"]) <= 60]
        times = [float(r["time"]) for r in sample]
        energies = np.array([float(r["log_energy"]) for r in sample])+np.log(2.)
        if scheme in ("alternate", "fixed_mean", "continuous"):
            top.plot(times, energies/np.log(10), label=label, color=color, ls=ls, lw=1.6)
        if scheme != "alternate":
            bottom.plot(times, np.exp(energies), label=label, color=color, ls=ls, lw=1.3)
    top.set_title("Energy at completed periods", loc="left", weight="bold")
    top.set(ylabel=r"$\log_{10}(E/E_0)$", xlim=(0,60))
    bottom.set(xlabel=r"Physical time  ($\omega=1$)", ylabel=r"$E/E_0$", ylim=(0,1.15), xlim=(0,60))
    for ax in (top, bottom):
        ax.grid(axis="y", color="#e1e5e1", lw=.7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.xaxis.set_major_locator(MultipleLocator(10))
        ax.legend(loc="upper left" if ax is top else "lower right", ncols=2, fontsize=7,
                  frameon=True)
    fig.savefig(args.data/"stability.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    main()
