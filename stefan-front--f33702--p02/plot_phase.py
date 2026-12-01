#!/usr/bin/env python3
"""Optional renderer. Requires matplotlib; the experiment itself uses the standard library."""
import argparse
import csv
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=Path("data/grid-phase.csv"))
    parser.add_argument("--out", type=Path, default=Path("data/grid-phase.png"))
    args = parser.parse_args()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    with args.csv.open() as source:
        rows = list(csv.DictReader(source))
    fig, axs = plt.subplots(3, 1, figsize=(7.5, 5.8), sharex=True, sharey=True)
    fig.subplots_adjust(left=.15, right=.96, top=.82, bottom=.15, hspace=.3)
    fig.suptitle("When a narrower melt interval increases front error",
                 y=.965, x=.1, ha="left", fontsize=15, fontweight="semibold")
    fig.text(.1,.895,"Ste = 3  ·  width 0.025 to 0.0125  ·  shaded samples have larger absolute error",
             fontsize=9, color="#34454d")
    for ax, n in zip(axs, (32, 64, 128)):
        samples = [r for r in rows if int(r["cells"]) == n]
        x = [float(r["coarse_cell_coordinate"])-5 for r in samples]
        y = [1000*float(r["abs_error_change"]) for r in samples]
        ax.axhline(0, color="#536872", linewidth=.8)
        ax.fill_between(x,y,0,where=[value>=0 for value in y],interpolate=True,color="#ffd9bc")
        ax.plot(x, y, color="#075c69", linewidth=1.8)
        ax.text(.012,.93, f"{n} cells", transform=ax.transAxes, va="top", fontsize=9)
        ax.tick_params(labelsize=9)
        ax.spines[["top","right"]].set_visible(False)
    axs[1].set_ylabel("Change in absolute half-front error × 1000",fontsize=10)
    axs[-1].set_xlim(0,1)
    axs[-1].set_xlabel("Progress across the same physical interval  (from x = 5/32 to 6/32)",fontsize=10)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)


if __name__ == "__main__":
    main()
