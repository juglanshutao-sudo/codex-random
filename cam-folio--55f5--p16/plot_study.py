"""Optional publication figure. Requires Matplotlib; the CLI/study need only stdlib."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from study import reference_angle, reference

root = Path(__file__).resolve().parent
with (root/"evidence/study/measurements.csv").open() as f:
    data = [r for r in csv.DictReader(f) if r["method"]=="midpoint"]
fig, (a,b) = plt.subplots(1,2,figsize=(10,4.4),layout="constrained")
phase = [i/400 for i in range(401)]
phi = [reference_angle("cycloidal",u,40,60,120) for u in phase]
best, peak, _ = reference("cycloidal",40,60,120)
a.plot(phase,phi,color="#185c5a",linewidth=2.4)
mid = reference_angle("cycloidal",.5,40,60,120)
a.axhline(26,color="#6b655d",linestyle="--",linewidth=1.1,label="26° limit")
a.scatter([best,.5],[peak,mid],color=["#185c5a","#a74424"],zorder=5)
a.annotate(f"Peak {peak:.2f}°",(best,peak),xytext=(.16,28.5),arrowprops=dict(arrowstyle="-",color=".5"),fontsize=9)
a.annotate(f"Midpoint {mid:.2f}°",(.5,mid),xytext=(.61,22),arrowprops=dict(arrowstyle="-",color=".5"),fontsize=9)
a.set(xlabel="Rise phase",ylabel="Pressure angle (degrees)",title="40 mm cycloidal rise over 120°",ylim=(-.5,31))
a.legend(frameon=False,loc="lower center")
laws = ("harmonic","cycloidal","345","4567")
colors = ("#377b7b","#34749a","#aa5a28","#80639f")
for i,(law,color) in enumerate(zip(laws,colors)):
    sub = [r for r in data if r["law"]==law]
    b.scatter([(.1,.5,1.).index(float(r["ratio"])) + (i-1.5)*.095 for r in sub],
              [float(r["error_deg"]) for r in sub],label=law,color=color,s=34,alpha=.85)
b.axhline(.5,color="#6b655d",linestyle="--",linewidth=1.1)
b.set(xticks=[0,1,2],xticklabels=["0.1","0.5","1.0"],xlabel="Lift / prime radius",
      ylabel="Peak minus midpoint (degrees)",title="Midpoint error across 36 rise schedules")
b.legend(frameon=False,ncol=2,fontsize=8,loc="upper left")
for ax in (a,b):
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y",alpha=.13)
fig.savefig(root/"evidence/study/pressure-study.png",dpi=160)
