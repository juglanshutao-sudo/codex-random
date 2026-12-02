"""Render the two follow-up measurements. Optional dependency: Matplotlib."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("evidence", type=Path, help="directory written by diagnostics.py")
parser.add_argument("output", type=Path)
args = parser.parse_args()


def rows(name):
    with (args.evidence / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


lengths = rows("length-summary.csv")
sync = rows("sync-summary.csv")
fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.8), layout="constrained")
for method, color, label in (("plain", "#434c55", "Plain rounding"),
                             ("tpdf", "#bb542a", "Triangular"),
                             ("sub", "#147780", "Subtractive")):
    group = [r for r in lengths if r["method"] == method]
    observed = [float(r["bin_power"]) for r in group]
    left.semilogy(range(3), observed, "-o", color=color, label=label, lw=2.1)
    if method != "plain":
        predicted = [float(r["analytic_floor"]) for r in group]
        left.plot(range(3), predicted, color=color, ls=":", lw=1.6)
left.set(xticks=range(3), xticklabels=["16,384", "32,768", "65,536"],
         xlabel="Samples per record", ylabel="Power in eight harmonic bins (LSB²)",
         title="Harmonic-bin power")
left.legend(frameon=False)
x = np.arange(4)
for offset, decoder, label, color in ((-0.16, "synced", "Synchronized", "#147780"),
                                      (0.16, "late_one", "One sample late", "#bb542a")):
    group = [r for r in sync if r["decoder"] == decoder]
    right.bar(x+offset, [float(r["error_power"]) for r in group], width=.29, color=color, label=label)
    right.plot(x+offset, [float(r["theory_error_power"]) for r in group],
               linestyle="none", marker="_", markersize=13, color="black")
right.set(xticks=x, xticklabels=["DC 0", "DC ¼", "DC ½", "Sine"],
          ylabel="Mean squared reconstruction error (LSB²)", title="Decoder synchronization",
          xlabel="Input (DC levels in LSB)")
right.legend(frameon=False)
for ax in (left, right):
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=.22)
    ax.spines[["top", "right"]].set_visible(False)
fig.savefig(args.output, dpi=150, facecolor="white")
