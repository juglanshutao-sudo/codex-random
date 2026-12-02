"""Optional report figure. python3 plot.py RUN_DIR output.png"""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

path, output = sys.argv[1:3]
with (Path(path)/"points.csv").open() as f:
    rows = list(csv.DictReader(f))
layouts = list(dict.fromkeys(r["layout"] for r in rows))
fig, axes = plt.subplots(len(layouts),2,figsize=(10,2.0*len(layouts)+1.6),
                         sharex=True,sharey=True,squeeze=False)
for (pair, layout) in zip(axes,layouts):
    lo, mid, hi = map(int,layout.split(","))
    for ax, model in zip(pair,("beta","sh")):
        subset = [r for r in rows if (r["layout"],r["model"]) == (layout,model)]
        t = [int(r["temp_c"]) for r in subset]
        ax.fill_between(t,[float(r["joint_lo_c"]) for r in subset],
                        [float(r["joint_hi_c"]) for r in subset],color="#98d6c6",alpha=.85)
        ax.plot(t,[float(r["nominal_error_c"]) for r in subset],c="#192d39",lw=1.7)
        ax.axhline(0,lw=.65,color="#7a8080")
        for anchor in ([lo,hi] if model=="beta" else [lo,mid,hi]):
            ax.scatter(anchor,0,facecolor="white",edgecolor="#b45514",s=34,zorder=3)
        ax.grid(axis="y",color="#d6dbdb",lw=.6)
        ax.spines[["top","right"]].set_visible(False)
        ax.xaxis.set_major_locator(MultipleLocator(20))
    pair[0].set_ylabel(f"{lo} to {hi} °C\nError (°C)")
axes[0,0].set_title("Two-point Beta",loc="left")
axes[0,1].set_title("Three-point Steinhart–Hart",loc="left")
for ax in axes[-1]:
    ax.set_xlabel("Nominal table temperature (°C)")
fig.suptitle("Moving calibration points changes the error away from them",x=.08,ha="left",fontsize=16)
fig.text(.08,.92,"Line: nominal fit     Shading: joint perturbation corners     Circles: nominal calibration points",fontsize=10)
fig.tight_layout(rect=(0,.02,1,.89))
fig.savefig(output,dpi=140,facecolor="white")
