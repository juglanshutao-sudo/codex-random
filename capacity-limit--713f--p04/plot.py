"""Render the recorded CSV; editing a caption cannot change the measurements."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render(csv_path, destination):
    with csv_path.open(encoding="utf8") as stream:
        records = list(csv.DictReader(stream))
    fig, (errors, temperatures) = plt.subplots(1, 2, figsize=(11, 4.65),
                                               gridspec_kw={"width_ratios": [1.65, 1]})
    fig.subplots_adjust(left=.085, right=.97, top=.78, bottom=.19, wspace=.32)
    colors = ["#a63603", "#6a51a3", "#07787d", "#205493"]
    methods = ["direct", "numerator", "threshold", "stable"]
    labels = ["Direct quotient", "Numerator only", "Balance cutoff", "Full rewrite"]
    for method, color, label in zip(methods, colors, labels):
        group = [r for r in records if r["method"] == method and r["group"] == "primary"]
        ks = sorted({int(r["k"]) for r in group})
        envelope = [max(float(r["abs_error"]) for r in group if int(r["k"]) == k) for k in ks]
        errors.semilogy(ks, envelope, label=label, color=color, lw=1.8)
    errors.grid(axis="y", alpha=.24)
    errors.set(xlabel=r"Gap exponent $k$  ($1-C_r=2^{-k}$)", ylabel="Max. absolute effectiveness error",
               xlim=(4,52), title="Worst error across five NTU values")
    errors.legend(frameon=False, fontsize=8, ncol=2)
    worst = max((r for r in records if r["method"] == "direct"), key=lambda r: float(r["abs_error"]))
    steps = [("primary", "52"), ("last_float", ""), ("equal", "")]
    for i, (scope, k) in enumerate(steps):
        group = {row["method"]: row for row in records
                 if row["group"] == scope and row["k"] == k and row["ntu"] == worst["ntu"]}
        for j, method in enumerate(("direct", "stable")):
            heat = float(group[method]["duty_W"])/1000
            x = i + (j-.5)*.36
            temperatures.bar(x, heat, width=.33, color=colors[0 if j==0 else -1],
                             label=("Direct" if j==0 else "Rewrite") if i==0 else None)
            temperatures.text(x, heat+.7, f"{heat:.1f}", ha="center", fontsize=8)
    temperatures.set(xticks=[0,1,2], xticklabels=[r"$2^{-52}$", r"$2^{-53}$", "0"],
                     xlabel=r"Gap $1-C_r$", ylabel="Heat duty (kW)", ylim=(0,41),
                     title=f'Last two gaps and equality: NTU {worst["ntu"]}')
    temperatures.legend(frameon=False, loc="upper right", fontsize=8)
    for ax in (errors, temperatures):
        ax.spines[["right","top"]].set_visible(False)
    fig.suptitle("Loss of precision near equal heat capacity rates", x=.085, ha="left",
                 fontsize=18, weight="bold", color="#183345")
    fig.text(.085, .035, "Steady single-pass counterflow  /  245 primary cases + 18 boundary controls  /  80-digit decimal reference",
             color="#465866", fontsize=9)
    fig.savefig(destination, dpi=145, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("figure", type=Path)
    args = parser.parse_args()
    render(args.csv, args.figure)
