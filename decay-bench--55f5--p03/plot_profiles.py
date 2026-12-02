"""Render the V3 held-out table. Optional figure dependency: matplotlib 3.10.8."""
import argparse
import csv
from pathlib import Path
import statistics


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.table.open() as source:
        rows = list(csv.DictReader(source))
    fig, ax = plt.subplots(figsize=(7.6, 4.5), layout="constrained")
    ax.axhspan(1 / 1.5, 1.5, color="#edf1f4")
    for bound in (1 / 1.5, 1.5):
        ax.axhline(bound, color="#84909c", ls="--", lw=1)
    ax.axhline(1, color="#8b98a1", lw=0.8)
    colors = ("#176984", "#a65220")
    for pos, factor in enumerate((0.5, 1.0, 2.0)):
        for j, knee in enumerate((0.1, 0.24)):
            group = [r for r in rows if float(r["knee_s"]) == knee and float(r["late_rt_factor"]) == factor]
            values = [float(r["late_over_early"]) for r in group if r["late_over_early"]]
            if not values:
                continue
            x = pos + (j - 0.5) * 0.28
            jitter = [x + (i - (len(values) - 1) / 2) * 0.009 for i in range(len(values))]
            ax.scatter(jitter, values, color=colors[j], s=22, alpha=0.73, zorder=3)
            ax.plot([x - 0.055, x + 0.055], [statistics.median(values)] * 2, color=colors[j], lw=2.7)
    ax.set(xlim=(-0.45, 2.45), xticks=[0, 1, 2], xticklabels=["0.5×", "1×", "2×"],
           xlabel="Generating late RT / early RT", ylabel="Estimated late / early local decay time")
    ax.set_title("Which slope changes reach both fitting windows?", loc="left", fontsize=14, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(handles=[Line2D([], [], color=c, marker="o", lw=0, label=f"Knee at {k:.2f} s")
                       for c, k in zip(colors, (0.1, 0.24))], loc="upper left", frameon=False)
    fig.savefig(args.output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
