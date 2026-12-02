"""Render the registered evidence without invoking the simulator."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

data = Path(__file__).resolve().parent / "evidence" / "v1"
with (data / "traces.csv").open() as stream:
    traces = list(csv.DictReader(stream))
with (data / "cases.csv").open() as stream:
    cases = list(csv.DictReader(stream))

fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
colors = ["#246458", "#b05229", "#304978"]
ax = axes[0]
for case, label, color in zip(("n1-g1-l0", "n8-g1-l0", "n8-g4-l0"),
                               ("One stage", "Uniform, 8 stages", "Taper 4, 8 stages"), colors):
    selected = [v for v in traces if v["case"] == case]
    ax.plot([float(v["t_over_elmore"]) for v in selected],
            [float(v["output_V"]) for v in selected], label=label, color=color)
ax.axhline(0.5, ls="--", lw=1, c="0.55")
ax.set(xlim=(0, 2.5), ylim=(-0.025, 1.025), xlabel="Time / Elmore moment E",
       ylabel="Far-end step response (V)", title="Half-amplitude crossing")
ax.legend(frameon=False, fontsize=9)
ax = axes[1]
for load, color, marker in zip((0, 1, 5), colors, ("o", "x", "+")):
    selected = [v for v in cases if float(v["load_pf"]) == load]
    ax.scatter([float(v["slowest_pole_share"]) for v in selected],
               [float(v["ln2_elmore_rel_error"]) for v in selected],
               marker=marker, label=f"{load} pF load", color=color, s=30, zorder=3)
ax.axvspan(0, 0.75, color="#f6e8d5", zorder=0)
ax.axvspan(0.98, 1.01, color="#dcefe5", zorder=0)
ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.set(xlabel="Slowest time constant / E", ylabel="Signed error of ln(2) E",
       xlim=(0.2, 1.015), title="Error across the 36 registered cases")
ax.legend(frameon=False, fontsize=9)
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="0.9", linewidth=0.7)
fig.savefig(data / "result.png", dpi=155, facecolor="white")
