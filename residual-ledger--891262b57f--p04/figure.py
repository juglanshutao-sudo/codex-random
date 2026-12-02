"""Render the primary result and the two residuals near a false success."""
import argparse
import csv
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    with (args.data / "strata.csv").open() as handle:
        strata = list(csv.DictReader(handle))
    with gzip.open(args.data / "traces.csv.gz", "rt") as handle:
        trace = [r for r in csv.DictReader(handle) if (r["grid"],r["spread"],r["seed"],r["arm"]) ==
                 ("16","2","0","plain32")]
    if not trace:
        parser.error("requires grid 16, spread 2, seed 0 in the trace archive")
    cfg = json.loads((args.data / "report.json").read_text())["configuration"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.8, 4.8), layout="constrained")
    colors = ["#a4adba", "#d98145", "#1c6972", "#516597"]
    labels = {"plain32":"Plain FP32", "early10":"Refresh at 10×", "late1":"Refresh at 1×", "plain64":"Plain FP64"}
    ticklabels = []
    for pos, (arm, lab) in enumerate(labels.items()):
        points = [r for r in strata if r["arm"] == arm]
        ticklabels = [r["grid"]+" / "+r["spread"] for r in points]
        y = [100*int(r["successes"])/int(r["n"]) for r in points]
        left.bar(np.arange(len(points))+(pos-1.5)*.19, y, .18, color=colors[pos], label=lab)
    left.set_xticks(range(len(ticklabels)), ticklabels, rotation=42, ha="right")
    left.set(xlabel="Grid side / scale spread", ylabel="Verified success (%)", ylim=(0,108),
             title="Returned solutions passing the independent check")
    left.legend(fontsize=8, ncols=2, loc="upper center", bbox_to_anchor=(.5,-.25), frameon=False)
    end = int(trace[-1]["products"])
    tail = [r for r in trace if int(r["products"]) >= end-15]
    xp = [int(r["products"]) for r in tail]
    for key, color, label in [("true_rel","#1c6972","Independent"), ("recursive_rel","#d98145","Recursive")]:
        right.semilogy(xp, [float(r[key]) for r in tail], marker="o", ms=3, color=color, label=label)
    right.axhline(cfg["tolerance"], color="#333333", linestyle=":", label="Target")
    right.set(xlabel="Algorithmic matrix-vector products", ylabel="Relative residual",
              title="False success in plain FP32 · grid 16, spread 2, seed 0")
    right.legend(fontsize=8, frameon=False)
    for ax in (left, right):
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y", alpha=.15)
    fig.savefig(args.image, dpi=160)


if __name__ == "__main__":
    main()
