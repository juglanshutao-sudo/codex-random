"""Plot cell-averaged downstream waves and their refinement curves."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--data", type=Path,default=Path("evidence/v3"))
root=parser.parse_args().data
rows=list(csv.DictReader((root/"wet-step.csv").open()))
profiles=list(csv.DictReader((root/"weak-profiles.csv").open()))
fig,(ax,bx)=plt.subplots(1,2,figsize=(10.5,4.1),layout="constrained")
colors={"HLL-HR":"#a45232","linear-characteristic":"#196965"}
names={"HLL-HR":"Hydrostatic HLL","linear-characteristic":"Linear characteristic"}
for method in colors:
    select=[r for r in profiles if r["method"]==method and int(r["cells"])==2048 and 5<=float(r["x_m"])<6.4]
    x=[float(r["x_m"]) for r in select]
    if method=="HLL-HR":
        ax.plot(x,[1e6*float(r["q_analytic"]) for r in select],color="#26252b",ls="--",lw=2,label="Analytic cell mean")
    ax.plot(x,[1e6*float(r["q_model"]) for r in select],marker="o",ms=3,lw=1.5,color=colors[method],label=names[method])
    refine=[r for r in rows if r["method"]==method and r["region"]=="downstream" and float(r["height"])==.8 and float(r["t"])==.55]
    bx.plot([int(r["cells"]) for r in refine],[100*float(r["relative_profile_error"]) for r in refine],marker="o",color=colors[method],label=names[method])
ax.set(title="Transmitted pulse at 0.55 s",xlabel="Downstream position (m)",ylabel="Discharge per width (10⁻⁶ m²/s)")
bx.set(title="Downstream profile error",xlabel="Solver cells (64 observation cells)",ylabel="Max error / analytic peak (%)",ylim=(0,48))
bx.set_xscale("log",base=2)
bx.set_xticks([128,256,512,1024,2048],["128","256","512","1024","2048"])
for axis in (ax,bx):
    axis.legend(frameon=False,fontsize=9)
    axis.spines[["top","right"]].set_visible(False)
    axis.grid(alpha=.18)
fig.savefig(root/"transmission.png",dpi=155)
