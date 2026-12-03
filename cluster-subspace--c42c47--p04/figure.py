"""Draw the two views from the saved CSV files."""
import argparse
import csv
from pathlib import Path
from matplotlib import pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("scan",type=Path)
parser.add_argument("png",type=Path)
args=parser.parse_args()
with (args.scan/"grid.csv").open() as f:
    grid=[r for r in csv.DictReader(f) if float(r["inner_over_eta"])==1e-5]
with (args.scan/"thresholds.csv").open() as f:
    bounds=[r for r in csv.DictReader(f) if float(r["inner_over_eta"])==1e-5]
threshold=float(bounds[0]["threshold_deg"])
fig,(ax,br)=plt.subplots(1,2,figsize=(10,4.9),width_ratios=[1.45,1.])
fig.subplots_adjust(left=.09,right=.972,top=.76,bottom=.18,wspace=.36)
fig.text(.09,.925,"When does the lowest eigenplane tilt?",fontsize=19,weight="bold",color="#19394b")
fig.text(.09,.855,r"Three real modes   /   fixed perturbation norm $\eta=10^{-3}$   /   inner gap $\delta/\eta=10^{-5}$",
         color="#4c626c",fontsize=10)
for a in (ax,br):
    a.spines[["right","top"]].set_visible(False)
    a.grid(axis="y",color="#e2e8e7",lw=.7)
    a.set_axisbelow(True)
for phi,color,label in [(0,"#956144","Within (0°)"),(45,"#08786f","Mixed (45°)"),(90,"#355c94","Across (90°)")]:
    rr=[r for r in grid if int(r["phi_deg"])==phi]
    ax.plot([float(r["outer_over_eta"]) for r in rr],[float(r["plane_deg"]) for r in rr],
            color=color,lw=2.2,label=label,drawstyle="steps-post" if phi==0 else "default")
ax.set_xscale("log",base=2)
ax.set_xlim(64,1/16)
ticks=[64,16,4,1,.25,.0625]
ax.xaxis.set_major_locator(FixedLocator(ticks))
ax.xaxis.set_major_formatter(FixedFormatter(["64","16","4","1","¼","¹⁄₁₆"]))
ax.set_ylim(-3,95)
ax.set_yticks([0,15,30,45,60,75,90])
ax.axhline(threshold,ls=":",color="black",lw=1)
ax.set(xlabel=r"Shrinking outer gap  $g/\eta$",ylabel="Largest principal angle (degrees)")
ax.legend(frameon=False,loc="upper left",fontsize=9)
br.set_title(f"First crossing of {threshold:g}°",loc="left",fontsize=12,weight="bold")
for row in bounds:
    if not row["first_above_ratio"]:
        continue
    phi=int(row["phi_deg"])
    lo=float(row["first_above_ratio"])
    hi=float(row["previous_ratio"] or lo)
    br.plot([lo,hi],[phi,phi],lw=3,color="#9aafa9")
    critical = row.get("critical_ratio")
    if critical:
        br.plot(float(critical),phi,"D",color="#08786f",ms=4.8)
    else:
        br.plot(lo,phi,"o",color="#08786f",ms=5)
br.set(xlabel=r"Outer gap  $g/\eta$",ylabel="Perturbation direction (degrees)",yticks=list(range(0,91,15)))
br.set_xlim(left=0)
fig.text(.09,.038,"Bars span successive samples. Diamonds mark refined crossings; 0° is a change in cluster membership." if "critical_ratio" in bounds[0] else "Dots give the first sampled exceedance. Each short bar reaches the preceding sampled gap.",
         fontsize=9,color="#4c626c")
with args.png.open("xb") as f:
    fig.savefig(f,format="png",dpi=155)
