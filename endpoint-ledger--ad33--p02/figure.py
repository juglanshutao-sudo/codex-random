"""Render the optional scientific figure from the archived experiment table."""
import argparse
import csv
import json
import math
from pathlib import Path


def draw(source, dest):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import LogLocator, NullLocator

    with source.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    navy, orange, teal = "#172f43", "#b64b26", "#067b79"
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": navy,
                         "text.color": navy, "xtick.color": navy, "ytick.color": navy})
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.7, 4.8), layout="constrained")
    fig.suptitle("Endpoint distance and three sources of quadrature error",
                 fontsize=19, weight="bold", x=0.5)
    for ax in (a,b,c):
        ax.set_yscale("log")
        ax.grid(axis="y", alpha=.22)
        ax.tick_params(labelsize=9)
        ax.yaxis.set_major_locator(LogLocator(base=10,numticks=8))
        ax.yaxis.set_minor_locator(NullLocator())
    for method, color, label in (("rounded", orange, "Rounded coordinate"),
                                 ("distance", teal, "Endpoint distance")):
        data = [r for r in rows if r["id"]=="alpha-right-0.5" and r["method"]==method]
        floor = math.ulp(2.0)
        a.plot([int(r["calls"]) for r in data], [max(float(r["abs_error"]),floor) for r in data],
               ".-", color=color, label=label)
        if method=="distance":
            a.plot([int(r["calls"]) for r in data], [float(r["midpoint_error"]) for r in data],
                   "--", color="#767779",label="Equal-call midpoint")
    a.set(xscale="log", xlabel="Function calls", ylabel="Absolute error (1 ULP floor)")
    a.set_title("Rounded right endpoint", loc="left", weight="bold")
    a.legend(frameon=False, fontsize=9, loc="center right", bbox_to_anchor=(1, .28))
    for field,color,label,style in (("abs_error", teal, "Endpoint-distance error","o-"),
                                    ("tail_mass", orange, "Analytic omitted mass","x--")):
        vals = [next(float(r[field]) for r in rows if r["id"]==f"tail-0.99-{L}"
                     and r["method"]=="distance" and r["level"]=="6") for L in range(2,7)]
        b.plot(range(2,7), vals,style, color=color, label=label, markersize=6)
    b.set(xlabel="Cutoff L (step fixed at 1/128)", ylabel="Absolute mass", xticks=range(2,7))
    b.set_title("Tail at power exponent 0.99", loc="left", weight="bold")
    b.legend(frameon=False, fontsize=9)
    data = [r for r in rows if r["id"]=="peak-1e-12" and r["method"]=="distance"]
    c.plot([int(r["calls"]) for r in data], [float(r["abs_error"]) for r in data],
           ".-",color=orange,label="True error")
    c.plot([int(r["calls"]) for r in data[1:]], [float(r["delta"]) for r in data[1:]],
           ".-",color=teal,label="Difference between levels")
    c.axhline(1e-8, color="#767779",ls="--",label="Stop tolerance")
    c.set(xscale="log", xlabel="Function calls", ylabel="Absolute difference")
    c.set_title("Missed interior peak", loc="left", weight="bold")
    c.legend(frameon=False, fontsize=9)
    fig.savefig(dest, dpi=145)
    plt.close(fig)


def phase_plot(source, dest):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    results = json.loads(source.read_text(encoding="utf-8"))
    centers = [case["center"] for case in results["cases"]]
    fig, ax = plt.subplots(figsize=(8.8,4.6), layout="constrained")
    for layout, color, marker, label in (("whole","#b64b26","o","Whole interval"),
                                         ("split","#067b79","s","Split at known center")):
        errors = [case[layout]["last_error"] for case in results["cases"]]
        ax.scatter(centers, errors, s=52, marker=marker, color=color, label=label, zorder=3)
    ax.axhline(results["tol"], color="#74777a", ls="--", label="Absolute tolerance")
    ax.set(yscale="log", xlabel="Peak center in the first coarse cell to the right of 0.5",
           ylabel="Final absolute error")
    ax.set_title(f'Known-center subdivision under a {results["budget_per_layout"]:,}-call cap',
                 fontsize=17, weight="bold", loc="left")
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y", alpha=.22)
    ax.legend(frameon=False, loc="center",bbox_to_anchor=(.5,.83))
    fig.savefig(dest,dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="由逐层原始表输出三幅对照图，需要 matplotlib")
    p.add_argument("--source", type=Path, default=Path("evidence/layers.csv"))
    p.add_argument("--out", type=Path, default=Path("evidence/comparison.png"))
    p.add_argument("--phase-source",type=Path,help="由峰位扫描摘要绘制分段对照图")
    args = p.parse_args()
    if args.phase_source:
        phase_plot(args.phase_source, args.out)
    else:
        draw(args.source, args.out)
