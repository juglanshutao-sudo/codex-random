"""Optional research figure. Requires Matplotlib 3.10.8."""
import csv
from fractions import Fraction as F
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out=Path(__file__).resolve().parent/"results"
with (out/"pair-witness.csv").open() as f:
    pair=list(csv.DictReader(f))
with (out/"regimes.csv").open() as f:
    regimes=list(csv.DictReader(f))

fig,axes=plt.subplots(1,2,figsize=(9.8,3.9),layout="constrained")
fig.patch.set_facecolor("#fcfaf6")
colors=["#ad512e","#16716c"]
for ax in axes:
    ax.set_facecolor("#fcfaf6")
    ax.spines[["right","top"]].set_visible(False)
    ax.grid(axis="y",color="#dedad0",lw=.7)
    ax.set_axisbelow(True)
ax=axes[0]
for name,color in zip(["high","low"],colors):
    seg=[r for r in pair if r["trace"]==name]
    t=[0]+[float(F(r["end_s"])) for r in seg]
    cumulative=[0]
    for r in seg:
        cumulative.append(cumulative[-1]+float(F(r["segment_mm"])))
    ax.plot(t,cumulative,color=color,lw=2.5,marker="o",label=name.capitalize()+" first minute")
ax.axvline(60,ls=":",color="#625d53",lw=1)
ax.set(title="A   Two histories, one tip",xlabel="Seconds after reset",ylabel="Cumulative rain (mm)",xticks=[0,30,60,90,120],yticks=[0,.05,.1,.15,.2])
ax.legend(frameon=False,loc="center",bbox_to_anchor=(.5,.51),fontsize=9)
ax=axes[1]
for name,color in zip(["box","drizzle"],colors):
    rs=[r for r in regimes if r["family"]==name]
    ax.plot([float(F(r["cap_factor"])) for r in rs],[float(r["mean_width_mm"]) for r in rs],
            marker="o",ms=6,lw=2.5,color=color,label={"box":"Box pulses","drizzle":"Intermittent drizzle"}[name])
ax.set(title="B   Width as the rate cap loosens",xlabel="Declared cap / true peak",ylabel="Mean bin width (mm of rain)",xticks=[1,1.5,2,2.5,3],ylim=(0,.42))
ax.legend(frameon=False,loc="lower right",fontsize=9)
for a in axes:
    a.title.set_fontweight("bold")
    a.title.set_position((.5,1.015))
fig.savefig(out/"identification.png",dpi=155)
