"""Plot measured evidence. Requires matplotlib in addition to NumPy."""
import csv
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from model import ORDERS, FLOOR, candidates, transfer

base = Path(__file__).resolve().parent
grid, chosen = candidates()
groups = {"Equal 120 / 240": [0,120,240], "Offset 110 / 245": [0,110,245],
          "Selected 60 / 200": chosen}
colors = ["#a94222","#77836a","#213f31"]
fig = Figure(figsize=(9,5),dpi=150,facecolor="#f6f4ed",layout="constrained")
FigureCanvasAgg(fig)
a, b = fig.subplots(1,2,gridspec_kw={"width_ratios":[1.45,1]})
fig.suptitle("Three probes, eleven roundness harmonics",x=.015,ha="left",fontsize=17,weight="bold")
for ax in (a,b):
    ax.set_facecolor("#f6f4ed")
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y",alpha=.18)
for (label,angles),color in zip(groups.items(),colors):
    a.plot(ORDERS,abs(transfer(angles,ORDERS)),marker="o",ms=3,color=color,label=label,lw=1.4)
a.axhspan(0,FLOOR,color="#a94222",alpha=.12)
a.set(xlabel="Harmonic order (cycles/revolution)",ylabel="Transfer magnitude |H|",xticks=ORDERS,
      title="A   Placement and harmonic gain")
a.legend(fontsize=8,loc="upper right",bbox_to_anchor=(1,-.13),ncol=2,frameon=False)
with (base/"evidence/held-out.csv").open() as f:
    rows=[r for r in csv.DictReader(f) if r["sigma_um"]=="0.06" and r["jitter_bound_deg"]=="0.0"]
rng=np.random.default_rng(12)
names=["equal","offset","grid"]
for i,(name,color) in enumerate(zip(names,colors)):
    vals=np.array([float(r["reported_subspace_rmse_um"]) for r in rows if r["layout"]==name])
    b.scatter(i+rng.uniform(-.13,.13,len(vals)),vals,c=color,alpha=.55,s=14,edgecolors="none")
    b.plot([i-.24,i+.24],[np.median(vals)]*2,color=color,lw=2.2)
b.set(xlim=(-.5,2.5),ylim=(0,None),xticks=range(3),xticklabels=["Equal\n4 / 11","Offset\n11 / 11","Selected\n11 / 11"],
      ylabel="Reported-subspace RMS error (µm)",xlabel="Reported / target harmonic count",title="B   24 held-out profiles")
fig.savefig(base/"evidence/experiment.png")
