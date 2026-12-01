"""Render the optional publication figure from saved sweep data (matplotlib)."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    colors = ("#233d57", "#147a78", "#bf612b")
    curves = defaultdict(lambda: defaultdict(list))
    with (args.data / "detuning.csv").open() as stream:
        for row in csv.DictReader(stream):
            curves[float(row["jitter"])][float(row["detuning"])].append(float(row["sys_over_str"]))
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.8, 4.2), width_ratios=(1.7, 1))
    for (jitter, group), color in zip(sorted(curves.items()), colors):
        x = sorted(group)
        left.fill_between(x, [min(group[d]) for d in x], [max(group[d]) for d in x],
                          color=color, alpha=0.12, linewidth=0)
        left.plot(x, [median(group[d]) for d in x], color=color, lw=1.7, label=f"±{jitter:g} cycles")
    left.axhline(1, ls="--", color="#474747", lw=0.9)
    left.set(xlabel="Detuning across the full transect (cycles)", ylabel="RMSE ratio (grid / stratified)",
             title="At 32 sites, the advantage reverses", xlim=(-2, 2), ylim=(0, 6.1))
    left.legend(frameon=False, fontsize=9, title="Phase jitter", title_fontsize=9, ncols=1)
    with (args.data / "fixed_fields.csv").open() as stream:
        fixed = [row for row in csv.DictReader(stream)
                 if row["jitter"] == "0.125" and row["field_seed"] == "11"]
    n = [int(row["sample_budget"]) for row in fixed]
    for metric, color, label in zip(("systematic", "stratified", "srs"), colors,
                                    ("Grid", "Stratified", "Random")):
        right.plot(n, [float(row[metric]) for row in fixed], label=label,
                   color=color, marker="o", ms=5)
    right.set(xlabel="Sites measured", ylabel="RMSE", xticks=n, ylim=(0, None),
              title="Same field, three budgets")
    right.legend(frameon=False, fontsize=9)
    for ax in (left, right):
        ax.grid(axis="y", alpha=.18)
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(args.out, dpi=180, bbox_inches="tight")


if __name__ == "__main__":
    main()
