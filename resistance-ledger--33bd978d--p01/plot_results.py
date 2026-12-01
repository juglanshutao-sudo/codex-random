"""Render the result figure from CSV outputs. Requires Matplotlib."""
import argparse
import csv
from math import log2
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize


def load(path):
    with path.open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path(__file__).resolve().parent/"evidence")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    runs = load(args.evidence/"panel"/"runs.csv")
    phases = load(args.evidence/"phase.csv")

    bg, ink, muted = "#f8f6f0", "#172c32", "#425c62"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": ink,
                         "axes.labelcolor": ink, "xtick.color": muted, "ytick.color": muted,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(12.8, 7.4), facecolor=bg)
    fig.text(.075, .90, "When a mesh misses a thermal barrier", fontsize=26,
             fontweight="bold", color=ink)
    fig.text(.075, .845, "Steady conduction through a layered wall  ·  reference flux from the exact series resistance",
             color=muted, fontsize=12)
    ax = fig.add_axes([.075, .31, .325, .39], facecolor=bg)
    curves = [r for r in runs if r["case"].startswith("refine-") and r["law"] == "arithmetic"]
    ns = [int(r["cells"]) for r in curves]
    ax.plot(ns, [100*(float(r["flux_ratio"])-1) for r in curves],
            color="#a04622", marker="o", lw=2.5, label="arithmetic")
    ax.plot(ns, [100*float(r["predicted_excess"]) for r in curves],
            color=ink, linestyle="none", marker="x", ms=7, label="ledger prediction")
    harmonic = [r for r in runs if r["case"].startswith("refine-") and r["law"] == "harmonic"]
    ax.plot([int(r["cells"]) for r in harmonic], [100*(float(r["flux_ratio"])-1) for r in harmonic],
            color="#117b76", lw=2, label="weighted harmonic")
    ax.set_xscale("log", base=2)
    ax.set_xticks(ns, ns)
    ax.set_yticks([0,5,10,15,20])
    ax.set_ylim(-1,21)
    ax.set_xlim(7,72)
    ax.set_ylabel("Excess heat flux (%)")
    ax.set_xlabel("Cells across the wall")
    ax.grid(axis="y", color="#d5d9ce", zorder=0)
    ax.set_title("Aligned material jump", loc="left", fontsize=15, weight="bold", pad=16)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    for sp in ("bottom", "left"):
        ax.spines[sp].set_color("#86968e")

    hm = fig.add_axes([.565, .31, .36, .39], facecolor=bg)
    widths = sorted({float(r["width_in_cells"]) for r in phases})
    vals = [[log2(float(r["q_ratio_midpoint"])) for r in phases if float(r["width_in_cells"])==w]
            for w in widths]
    colors = LinearSegmentedColormap.from_list("flux", ["#00364a", "#197c83", "#f4efdb", "#d47444", "#812737"])
    img = hm.imshow(vals, origin="lower", aspect="auto", cmap=colors, norm=Normalize(-6,6),
                    interpolation="nearest", extent=[-1/128, 127/128, -.5, len(widths)-.5])
    hm.set_yticks(range(len(widths)), ["1/16","1/8","1/4","1/2","3/4","1","1½","2"])
    hm.set_xticks([0,.25,.5,.75], ["0","¼","½","¾"])
    hm.set_xlabel("Barrier start within one mesh cell")
    hm.set_ylabel("Barrier width (cell units)")
    hm.set_title("Barrier translated across the mesh", loc="left", fontsize=15, weight="bold", pad=16)
    cbax = fig.add_axes([.565,.16,.36,.018])
    cb = fig.colorbar(img, cax=cbax, orientation="horizontal", ticks=[-6,-3,0,3,6])
    cb.ax.set_xticklabels(["1/64×","1/8×","1×","8×","64×"])
    cb.outline.set_visible(False)
    cb.set_label("Midpoint harmonic flux / physical flux")
    fig.text(.075,.16,"Contrast 100:1. The summed face deficit\npredicts the flux excess at every refinement.",
             fontsize=10, color=muted, linespacing=1.45)
    fig.text(.075,.055,"16-cell translation panel  ·  insulating conductivity 0.001  ·  64 offsets per width",
             fontsize=9, color=muted)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150, metadata={"Software":"Resistance Ledger"})
    plt.close(fig)


if __name__ == "__main__":
    main()
