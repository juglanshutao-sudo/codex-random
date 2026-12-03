"""Render the published population/finite-sample figure from study outputs."""
import csv
from fractions import Fraction
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "evidence")
with (folder / "phase.csv").open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
with (folder / "exact.csv").open(encoding="utf-8") as f:
    sample = list(csv.DictReader(f))

def number(value):
    return float(Fraction(value))

grid = sorted({number(r["old_mix"]) for r in rows})
loc = {v: i for i,v in enumerate(grid)}
delta = np.zeros((len(grid),len(grid)))
for row in rows:
    delta[loc[number(row["new_mix"])],loc[number(row["old_mix"])]] = number(row["crude_diff"])
fig, (left,right) = plt.subplots(1,2,figsize=(10.8,4.4),layout="constrained")
fig.suptitle("Failure odds under two load classes", x=.055, ha="left", weight="bold",size=17)
common = dict(fontsize=12,loc="left",pad=12)
left.set_title("A   Population reversal boundary", **common)
right.set_title("B   Finite-sample direction", **common)
bound = max(abs(delta.min()),abs(delta.max()))
image = left.pcolormesh(grid,grid,delta,cmap="RdBu_r",norm=TwoSlopeNorm(vcenter=0,vmin=-bound,vmax=bound),
                        shading="auto",rasterized=True)
boundary = [number(next(r["tie_at"] for r in rows if number(r["old_mix"])==v)) for v in grid]
left.plot(grid,boundary,color="#191919",lw=2, label="Equal failure risk")
left.plot([.75],[.25],marker="D",mec="white",color="#171717",label="Reversal design")
left.set(xlim=(0,1),ylim=(0,1),xlabel="Old version: heavy-load share",ylabel="New version: heavy-load share")
left.legend(loc="upper left",fontsize=8,framealpha=.94)
bar = fig.colorbar(image,ax=left,pad=.02,aspect=28)
bar.set_label("New minus old failure probability",size=9)
for design,method,color,marker,label in [
        ("reversal","crude","#a3333f","o","Reversal design, crude"),
        ("reversal","standardized","#266c75","D","Reversal design, standardized"),
        ("balanced","standardized","#49423d","s","Balanced design, either method")]:
    series = [r for r in sample if (r["design"],r["method"],r["direction"])==(design,method,"higher")]
    right.plot([int(r["n_per_version"]) for r in series],[float(r["decimal"]) for r in series],
               color=color,marker=marker,lw=2,label=label)
right.set(xticks=[16,48,128],ylim=(-.04,1.04),xlabel="Units per version",
          ylabel="P(estimated failure risk higher for new version)")
right.grid(axis="y",alpha=.22)
right.legend(loc="center right",fontsize=8,frameon=False)
for ax in (left,right):
    ax.spines[["right","top"]].set_visible(False)
fig.savefig(folder / "overview.png",dpi=165)
