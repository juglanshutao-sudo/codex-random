"""由 V1 表和原始约束重建刊用图。需要 matplotlib >= 3.6。"""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from ledger import CASES, Pool


def build(data, out):
    with (data / "granularity.csv").open() as source:
        grains = list(csv.DictReader(source))
    paper, ink, grid = "#faf8f3", "#172d31", "#c6cbc5"
    teal, orange, graphite = "#006e68", "#a53a20", "#63727b"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.edgecolor": grid, "axes.labelcolor": ink,
                         "xtick.color": ink, "ytick.color": ink, "text.color": ink})
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.9, 5.5))
    fig.patch.set_facecolor(paper)
    fig.subplots_adjust(left=.08, right=.97, bottom=.20, top=.72, wspace=.36)
    for panel in (ax, bx):
        panel.set_facecolor(paper)
        panel.spines[["top", "right"]].set_visible(False)
        panel.tick_params(length=0, pad=6)
        panel.set_axisbelow(True)
        panel.grid(axis="y", color=grid, alpha=.58, linewidth=.65)
    fig.text(.075,.91,"Integer jobs in a two-resource pool", size=24, weight="bold")
    fig.text(.077,.845,"Exact enumeration  /  CPU and memory  /  two backlogged tenants",
             color=graphite, size=11)
    pool = Pool(*CASES["tradeoff"])
    points = [(a,b) for a in range(3) for b in range(13) if min(pool.remaining((a,b)))>=0]
    ax.fill([0, 0, 2], [0, 12, 0], color="#e0e9e3", alpha=.8)
    ax.plot([0, 2], [12, 0], color=graphite, lw=1)
    ax.scatter(*zip(*points), color=graphite, s=22, zorder=3)
    ax.scatter([1], [6], color=teal, s=83, zorder=4, marker="D")
    ax.scatter([0], [12], color=orange, s=95, zorder=4, marker="s")
    ax.annotate("12 jobs  /  B only", (0,12), xytext=(10,0), textcoords="offset points", va="center", color=orange)
    ax.annotate("7 jobs  /  equal shares", (1,6), xytext=(10,3), textcoords="offset points", color=teal)
    ax.set(xlim=(-.12,2.15), ylim=(-.5,13), xticks=[0,1,2], yticks=[0,3,6,9,12],
           xlabel="A jobs  ·  each uses (6, 1)", ylabel="B jobs  ·  each uses (1, 1)")
    ax.set_title("Feasible allocations at (12, 12)", loc="left", size=12, weight="bold", pad=12)
    policies = [("fluid", "Continuous DRF", ink, "--", None),
                ("dominant","Dominant",teal,"-","o"), ("count","Task count",graphite,":","^"),
                ("cpu","CPU share",orange,"-.","s")]
    for policy, title, color, style, marker in policies:
        rows = [r for r in grains if r["policy"] == policy]
        bx.plot([int(r["split"]) for r in rows], [float(Fraction(r["min_share"])) for r in rows],
                label=title, color=color, ls=style, marker=marker, markersize=4, lw=1.7)
    bx.set_xscale("log",base=2)
    bx.set(xticks=[1,2,4,8,16,24], xticklabels=["1","2","4","8","16","24"],
           ylim=(0,.82), yticks=[0,.2,.4,.6,.8], xlabel="Equal pieces per original task", ylabel="Lower dominant share")
    bx.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    bx.set_title("Granularity at (13, 11)", loc="left", size=12, weight="bold", pad=12)
    bx.legend(loc="lower left", ncol=2, frameon=False, fontsize=8)
    fig.text(.077,.048,"Left: every dot is feasible.     Right: A uses (5, 2), B uses (1, 4). Demand ratios are fixed as pieces shrink.",
             color=graphite, size=9)
    fig.savefig(out, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=Path("evidence/v1"))
    p.add_argument("--out", type=Path, default=Path("evidence/v1/two-pool.png"))
    args = p.parse_args()
    build(args.data, args.out)
