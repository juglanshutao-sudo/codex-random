"""Static, offline research plate for the fixed study."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from study import KNOT_COUNTS, fits, knots, plateau

COLORS = {"linear": "#586275", "pchip": "#136c67", "natural": "#ad431a"}


def plot(path, summary, cells):
    w = summary["largest_plateau_escape"]
    x = knots(w["n"], w["jitter"], w["seed"] or 0)
    xs = np.linspace(0, 1, 1200)
    methods = fits(x, plateau(x))
    with plt.rc_context({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.facecolor": "#faf8f2",
                         "axes.facecolor": "#faf8f2", "text.color": "#20221e"}):
        fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.7))
        fig.subplots_adjust(left=.075, right=.965, bottom=.19, top=.75, wspace=.34)
        fig.text(.075, .92, "When monotone samples bend backward", fontsize=22,
                 fontfamily="DejaVu Serif")
        fig.text(.076, .835, "MONOTONE BENCH   /   IRREGULAR GRID EXPERIMENT",
                 fontsize=9, color="#605d50")
        left.plot(xs, plateau(xs), color="#acaaa3", lw=3.8, label="truth")
        styles = {"linear": "--", "pchip": "-", "natural": "-."}
        for method, p in methods.items():
            left.plot(xs, p(xs), styles[method], color=COLORS[method],
                      lw=1.8, label=method)
        left.scatter(x, plateau(x), s=18, c="#171717", zorder=5, label="knots")
        ex = w["escape_x"]
        left.scatter([ex], [methods["natural"](ex)], color=COLORS["natural"],
                     facecolors="none", s=96, linewidth=1.6)
        left.set_title(f'Largest plateau escape · n={w["n"]}, j={w["jitter"]}, seed={w["seed"]}', loc="left", fontsize=10)
        left.set(xlabel="Input x", ylabel="Normalized response", xlim=(-.025, 1.025))
        left.legend(loc="lower right", ncols=1, fontsize=8, frameon=False)
        for method in methods:
            values = [next(c["median_rms"] for c in cells if c["truth"] == "smooth"
                           and c["jitter"] == .45 and c["n"] == n and c["method"] == method)
                      for n in KNOT_COUNTS]
            right.plot(KNOT_COUNTS, values, styles[method], lw=2,
                       marker="o", color=COLORS[method], label=method)
        right.set_title("Smooth truth · j=0.45 · 24 paired grids", loc="left", fontsize=10)
        right.set(yscale="log", xlabel="Number of knots", ylabel="Median domain RMS error")
        right.set_xticks(KNOT_COUNTS)
        right.legend(fontsize=8, frameon=False)
        for axis in (left, right):
            axis.grid(axis="y", alpha=.19)
        fig.savefig(path, dpi=160)
        plt.close(fig)
