"""Render the archived experiment with Matplotlib. Run from the project directory."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

with Path("evidence/sweep.csv").open() as source:
    rows = list(csv.DictReader(source))
fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(8, 5.9), layout="constrained")
fig.suptitle("Fog from two unsaturated airstreams", x=.1, ha="left", fontweight="bold", fontsize=16)
top.set_title("Cold inlet 5 °C  /  warm inlet 35 °C  /  both at 80% RH", loc="left", fontsize=10)
for pressure, color, style in ((75.0, "#388076", "--"), (101.325, "#112b5e", "-"), (115.0, "#aa4c27", "-.")):
    group = [r for r in rows if float(r["pressure_kpa"]) == pressure]
    x = [100 * float(r["warm_fraction"]) for r in group]
    # A single trial curve avoids three almost coincident lines.
    if pressure == 101.325:
        top.plot(x, [float(r["trial_rh_percent"]) for r in group], color=color, linewidth=2)
    bottom.plot(x, [float(r["liquid_g_kg_da"]) for r in group], color=color, linestyle=style,
                linewidth=2, label=f"{pressure:g} kPa")
top.axhline(100, color="#63707d", linestyle=":", linewidth=1.4)
top.text(99, 101.5, "Saturation", ha="right", fontsize=9, color="#424e5d")
top.set_ylabel("All-vapor trial RH (%)\nat 101.325 kPa")
bottom.set_ylabel("Liquid water\n(g/kg dry air)")
bottom.set_xlabel("Warm stream share of inlet dry-air mass flow (%)")
bottom.legend(frameon=False, loc="upper right")
bottom.set_ylim(-.025, .76)
bottom.set_xlim(0, 100)
for ax in (top, bottom):
    ax.spines[["right", "top"]].set_visible(False)
    ax.grid(axis="x", lw=.45, alpha=.3)
fig.savefig("evidence/fog-window.png", dpi=155)
