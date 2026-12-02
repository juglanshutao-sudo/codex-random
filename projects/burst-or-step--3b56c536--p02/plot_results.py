"""Optional figure renderer. Input files come from the study CLI."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from burst import ROOT

def draw():
    base = ROOT / "results"
    sample = json.loads((base / "sample.json").read_text())
    fits = json.loads((base / "sample-fit.json").read_text())
    with (base / "cells.csv").open() as stream:
        cells = list(csv.DictReader(stream))
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 3.8), constrained_layout=True,
                                      gridspec_kw={"width_ratios":[1.3,1]})
    colors = {"squared":"#aa4e10", "capped":"#13716e"}
    left.scatter(range(len(sample["samples"])), sample["samples"], s=10, color="#777", label="Samples")
    for loss in colors:
        segs = fits[loss]["segments"]
        left.stairs([s["level"] for s in segs], [s["start"]-0.5 for s in segs]+[segs[-1]["stop"]-.5],
                    baseline=None, color=colors[loss], linewidth=2.4 if loss=="squared" else 1.7,
                    linestyle="-" if loss=="squared" else "--", label=loss.capitalize())
    left.set(title="A   One-sample artifact, level 5", xlabel="Sample index", ylabel="Instrument level")
    left.legend(frameon=False)
    for level, mark in [(3, "o"), (5, "s")]:
        for loss in colors:
            group = [c for c in cells if c["kind"]=="artifact" and c["loss"]==loss and int(c["pulse_level"])==level]
            right.plot([int(c["duration"]) for c in group], [float(c["event_detection"]) for c in group],
                       color=colors[loss], linestyle="-" if level==3 else "--", marker=mark,
                       fillstyle="none" if level==5 else "full", markersize=8 if level==5 else 4,
                       label=f"{loss.capitalize()}, level {level}")
    right.set(title="B   Pulse recovered as a segment", xlabel="Pulse duration (samples)",
              ylabel="Fraction of 24 traces", xticks=[1,2,4,8], ylim=(-.06,1.08))
    right.legend(frameon=False, loc="center right", fontsize=8)
    for ax in [left,right]:
        ax.spines[["right","top"]].set_visible(False)
        ax.grid(axis="y", alpha=.18)
    fig.savefig(base / "duration-response.png", dpi=145)
    plt.close(fig)

if __name__ == "__main__":
    draw()
