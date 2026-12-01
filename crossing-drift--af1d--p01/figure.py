"""Render the research figure from a generated summary (optional Matplotlib dependency)."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.summary.open(newline="") as inp:
        rows = list(csv.DictReader(inp))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios":[1.6,1]},
                                layout="constrained")
    colors = {"exact": "#146b66", "verlet": "#962f45", "rk4": "#354d8d"}
    for source, color in colors.items():
        for method, style in (("linear", "--"), ("hermite", "-")):
            cells = sorted((r for r in rows if r["source"] == source and r["suite"] != "grazing"
                            and r["event"] == "8" and r["locator"] == method),
                           key=lambda r: -float(r["step"]))
            ax.plot(range(4), [float(r["median_absolute_error"]) for r in cells],
                    marker="o" if method == "linear" else "x", ls=style, color=color)
    ax.set_yscale("log")
    ax.set_ylabel("Median absolute timing error (time units)")
    ax.set_title("Eighth upward crossing · level 0.35", loc="left")
    ax.legend(handles=[Line2D([], [], color=c, label=s.upper() if s == "rk4" else s.title())
                       for s, c in colors.items()] +
                      [Line2D([], [], color="#333", ls=sty, label=loc)
                       for loc, sty in [("Linear", "--"), ("Hermite", "-")]],
              ncol=2, fontsize=8, loc="lower left")
    shares = []
    for den in (8, 16, 32, 64):
        cells = [r for r in rows if r["suite"] == "grazing" and r["locator"] == "linear"
                 and float(r["step"]) == 1 / den]
        shares.append(sum(int(r["matched"]) for r in cells) / sum(int(r["expected"]) for r in cells))
    bx.bar(range(4), shares, width=.62, color="#146b66")
    for i, share in enumerate(shares):
        bx.text(i, share + .025, f"{share:.0%}", ha="center", fontsize=10)
    bx.set_ylim(0, 1.15)
    bx.set_yticks([0,.25,.5,.75,1],["0%","25%","50%","75%","100%"])
    bx.set_ylabel("Share of 256 upward crossings detected")
    bx.set_title("Near the peak · level 0.9999", loc="left")
    for axis in (ax, bx):
        axis.set_xticks(range(4), ["1/8", "1/16", "1/32", "1/64"])
        axis.set_xlabel("Time step")
        axis.grid(axis="y", alpha=.2)
        axis.set_axisbelow(True)
        axis.spines[["top", "right"]].set_visible(False)
    fig.savefig(args.output, dpi=150)


if __name__ == "__main__":
    main()
