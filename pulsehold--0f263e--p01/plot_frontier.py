"""Plot two deployment-drift diagnostics from the measured CSV outputs."""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

source, target = map(Path, sys.argv[1:])
with (source / "drift.csv").open() as f:
    frontier = list(csv.DictReader(f))
with (source / "passenger-groups.csv").open() as f:
    groups = list(csv.DictReader(f))

fig, axes = plt.subplots(1, 2, figsize=(11, 4.1))
for key, color, title in (("aligned", "#185b73", "Grid-aligned arrivals"), ("jittered", "#984f33", "Off-grid arrivals")):
    rows = [r for r in frontier if r["panel"] == key]
    xs = [int(r["shift_s"]) for r in rows]
    axes[0].fill_between(xs, [float(r["low"]) for r in rows], [float(r["high"]) for r in rows],
                         color=color, alpha=.13, linewidth=0)
    axes[0].plot(xs, [float(r["delta"]) for r in rows], color=color, label=title)
for key, color, title in (("transfer", "#185b73", "Transfer wait"), ("ride", "#984f33", "Onboard delay"),
                          ("downstream", "#716987", "Downstream wait")):
    rows = [r for r in groups if r["panel"] == "aligned" and r["group"] == key]
    axes[1].plot([int(r["shift_s"]) for r in rows], [float(r["delta_minutes_per_pulse"]) for r in rows],
                 color=color, label=title)
for ax, title in zip(axes, ("Total difference and pointwise 95% interval", "Passenger groups · grid-aligned panel")):
    ax.axhline(0, color="#25302f", linewidth=.8)
    ax.set_title(title, loc="left", fontsize=11)
    ax.legend(frameon=False, loc="upper left", fontsize=8)
    ax.set_xlabel("Added feeder delay (seconds)")
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y", alpha=.14)
axes[1].legend(frameon=False, loc="center left", bbox_to_anchor=(0, .34), fontsize=8)
axes[0].set_ylabel("Difference in passenger-minutes / connection")
fig.text(.055, .012, "Residual-distribution rule minus tuned point ETA. Negative values are time savings. All 61 shifts reuse the same 32 days.", fontsize=8)
fig.tight_layout(rect=(0,.05,1,1))
fig.savefig(target, dpi=150)
