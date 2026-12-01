"""Render a reproducible overview from summary.csv. Requires matplotlib."""
import argparse
import csv
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

REGIMES = ("announced", "false-alarm", "late-pulse")
STRATEGIES = ("oracle", "rolling", "reserve")
COLORS = ("#44556a", "#006f77", "#a64c2c")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.summary.open() as f:
        rows = list(csv.DictReader(f))
    columns = (("shortage_m3", "Water shortage", "1,000 m³", 1000),
               ("spill_m3", "Spilled water", "1,000 m³", 1000),
               ("energy_mwh", "Electricity", "MWh", 1))
    fig, axes = plt.subplots(1, 3, figsize=(10.8, 4.7))
    for ax, (field, title, units, scale) in zip(axes, columns):
        for j, strategy in enumerate(STRATEGIES):
            groups = [[float(r[field])/scale for r in rows
                       if r["strategy"] == strategy and r["scenario"].split("/")[0] == regime]
                      for regime in REGIMES]
            centers = [i+(j-1)*0.24 for i in range(3)]
            bars = ax.bar(centers, [mean(g) for g in groups], width=0.205, color=COLORS[j], label=strategy)
            for x, g, bar in zip(centers, groups, bars):
                ax.plot([x,x], [min(g),max(g)], lw=1.15, color="#262626")
                ax.plot([x], [bar.get_height()], marker="_", markersize=6, color="white")
        ax.set_xticks(range(3), ["On time", "False\nalarm", "3 days\nlate"])
        ax.set_ylabel(units)
        ax.set_title(title, loc="left", fontweight="bold")
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce1e1", linewidth=0.7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    fig.suptitle("Release decisions under uncertain inflow", x=.065, ha="left", fontsize=18)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(.055,.89),
               ncol=3, frameon=False)
    fig.text(.065, .035, "Bars show 8-seed means; vertical lines span observed minima to maxima.   •   24-day synthetic episodes")
    fig.subplots_adjust(left=.07, right=.98, bottom=.22, top=.72, wspace=.42)
    fig.savefig(args.output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
