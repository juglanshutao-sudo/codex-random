"""Render recorded CSVs using Matplotlib's non-interactive backend."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--data", type=Path, default=Path("evidence"))
args = parser.parse_args()
data = args.data
rows = list(csv.DictReader((data/"matrix.csv").open()))
profiles = list(csv.DictReader((data/"case"/"profiles.csv").open()))
fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.8, 4.6), constrained_layout=True)
colors = ["#15605f", "#427dac", "#b46d22", "#8e3c42"]
for (bed, height, name), color in zip([("hill",.8,"Smooth hill 0.80 m"),("step",.45,"Step 0.45 m"),("step",.8,"Step 0.80 m"),("step",1.2,"Exposed sill 1.20 m")], colors):
    pick = [r for r in rows if r["method"]=="centered" and float(r["amplitude"])==0 and r["bed"]==bed and float(r["height"])==height]
    ax.plot([int(r["cells"]) for r in pick],[float(r["background"]) for r in pick], "o-", label=name, color=color)
ax.set(xlabel="Number of cells", ylabel="Final background |q| max (m²/s)", title="Spurious flow at rest", ylim=(0,1.08), xticks=[32,64,128])
ax.legend(loc="center right", bbox_to_anchor=(1., .77), framealpha=.94, edgecolor="none", fontsize=8)
for method, color in [("centered",colors[-1]),("hydrostatic",colors[0])]:
    pick = [r for r in profiles if r["method"]==method and float(r["t"])==.55]
    bx.plot([float(r["x"]) for r in pick], [float(r["q"]) for r in pick], label=method, color=color)
bx.set_yscale("symlog",linthresh=1e-5)
bx.axvline(5, color="#888", linestyle=":", label="sill")
bx.legend(frameon=False,fontsize=8)
bx.set(xlabel="Position (m)",ylabel="Discharge per width (m²/s), symlog",title="Flow after a 1 mm pulse, t = 0.55 s")
for axis in (ax,bx):
    axis.grid(alpha=.18)
    axis.spines[["top","right"]].set_visible(False)
fig.savefig(data/"comparison.png", dpi=160)
