"""Regenerate the research figure from the exported study rows, using Matplotlib."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

here = Path(__file__).parent
with (here / "registered/trials.csv").open() as stream:
    rows = [r for r in csv.DictReader(stream) if r["window"] == "hann"]

fig, (first, second) = plt.subplots(1, 2, figsize=(9.8, 3.9), layout="constrained")
ink, amber, blue = "#273743", "#aa4c18", "#176f78"
fig.suptitle("One spectral peak, two frequency estimates", fontsize=18, color=ink)
for ax in (first, second):
    ax.axhline(0, color="#98a3a3", linewidth=.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_ylabel("Signed error (FFT bins)")
for method, color, name in [("integer", amber, "Integer bin"), ("quadratic", blue, "Log parabola")]:
    isolated = [r for r in rows if r["condition"] == "moderate"]
    offsets = sorted({float(r["offset_bins"]) for r in isolated})
    samples = [np.array([float(r[method + "_error_bins"]) for r in isolated
                        if float(r["offset_bins"]) == off]) for off in offsets]
    mid = np.array([np.median(s) for s in samples])
    bands = np.array([np.quantile(s, [.05, .95]) for s in samples])
    first.errorbar(offsets, mid, yerr=(mid - bands[:, 0], bands[:, 1] - mid), fmt="o",
                   color=color, label=name, capsize=4)
    mixture = [r for r in rows if r["condition"] == "unresolved"]
    degrees = [int(r["replicate"]) for r in mixture]
    second.scatter(degrees, [float(r[method + "_error_bins"]) for r in mixture],
                   color=color, marker="x" if method == "integer" else "o", alpha=.8, s=16)
first.set_title("Isolated tone · 10 dB")
first.set_xlabel("True offset from nearest bin")
first.set_ylim(-.52, .52)
first.legend(frameon=False)
first.text(.02, .03, "Median and 5–95% sample quantiles", transform=first.transAxes,
           color=ink, fontsize=8)
second.set_title("On-grid tone + 0.75-bin neighbor · 30 dB")
second.set_xlabel("Paired replicate")
second.set_ylim(-.52, .52)
fig.savefig(here / "paired-errors.png", dpi=150)
