"""Render the study figure from archived CSV and the explicit coarse-bin witnesses."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def render(folder):
    with (folder / "replicates.csv").open() as f:
        rows = list(csv.DictReader(f))
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.4, 3.9), layout="constrained")
    for n, color, marker in [("200", "#cf612e", "o"), ("2000", "#216776", "^")]:
        selected = [r for r in rows if r["classes"] == "2" and r["n"] == n and r["threshold"] == "0"
                    and r["bins"] == "equal"]
        paired = {m: [float(r["population_tv"]) for r in selected if r["method"] == m]
                  for m in ["nearest", "corrected"]}
        left.scatter(paired["nearest"], paired["corrected"], s=26, alpha=.74,
                     color=color, marker=marker, label=f"n = {n}")
    left.plot([0, .18], [0, .18], linestyle="--", color="#616161", linewidth=1)
    left.set(xlim=(-.005, .18), ylim=(-.005, .18), aspect="equal",
             xlabel="Nearest-class population TV", ylabel="Corrected population TV",
             title="Paired errors across 32 repeats")
    left.legend(frameon=False, loc="upper left")
    w = json.loads((folder / "coarse.json").read_text())
    lo, hi = w["ranges"][0]["min_population"], w["ranges"][0]["max_population"]
    x = np.arange(len(lo))
    for dx, vals, color, label in [(-.18, lo, "#216776", "Population A"), (.18, hi, "#cf612e", "Population B")]:
        right.bar(x + dx, vals, .35, color=color, label=label)
    right.set(xticks=x, xticklabels=w["radii"], ylim=(0, .86), xlabel="Sphere radius",
              ylabel="Number fraction", title="Two populations, identical section bins")
    right.legend(frameon=False)
    for ax in (left, right):
        ax.spines[["right", "top"]].set_visible(False)
    fig.savefig(folder / "section-study.png", dpi=150)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, default=Path("examples"))
    render(parser.parse_args().dir)
