"""Draw coverage and its marginal 95% Wilson intervals, one panel per load."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cells", type=Path)
    parser.add_argument("figure", type=Path)
    args = parser.parse_args()
    with args.cells.open(newline="") as f:
        data = [{key:float(value) for key, value in row.items()} for row in csv.DictReader(f)]
    loads = sorted({row["load"] for row in data})
    fig, axes = plt.subplots(1, len(loads), figsize=(2.9*len(loads), 3.8),
                             squeeze=False, sharey=True, layout="constrained")
    for ax, load in zip(axes.flat, loads):
        group = sorted((r for r in data if r["load"] == load), key=lambda r:r["cycles"])
        ticks = list(range(len(group)))
        for method, name, color, offset, marker in (
            ("reg", "Regenerative", "#17725c", -.055, "o"),
            ("iid", "Customer IID", "#ab451e", .055, "s")):
            y = [r[method+"_coverage"] for r in group]
            below = [r[method+"_coverage"]-r[method+"_wilson_lo"] for r in group]
            above = [r[method+"_wilson_hi"]-r[method+"_coverage"] for r in group]
            ax.errorbar([i+offset for i in ticks], y, [below, above], label=name,
                        marker=marker, color=color, capsize=3, linewidth=1.6, markersize=5)
        ax.axhline(.95, color="#707880", ls="--", lw=1, label="Nominal 95%")
        ax.set(xticks=ticks, xticklabels=[int(r["cycles"]) for r in group], ylim=(0,1.04),
               title=f"Utilization {load:.0%}", xlabel="Complete cycles")
        ax.grid(axis="y", alpha=.18)
        ax.spines[["right","top"]].set_visible(False)
    axes[0,0].set_ylabel("Coverage probability")
    handles, labels = axes[0,-1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncols=3, fontsize=9, frameon=False)
    fig.savefig(args.figure, dpi=160)


if __name__ == "__main__":
    main()
