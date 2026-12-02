"""Figure reconstructed directly from the exported report and exact discrete PMFs."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

BASE = Path("evidence")
report = json.loads((BASE/"reversal.json").read_text())
plans = {row["k"]: row for row in report["plans"]}
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,
                     "axes.spines.right":False,"axes.spines.left":False,"axes.spines.bottom":False,
                     "xtick.major.size":0,"ytick.major.size":0,"axes.labelcolor":"#373f43",
                     "ytick.color":"#4f5b60","xtick.color":"#4f5b60"})
fig = plt.figure(figsize=(11,7),facecolor="white")
fig.text(.075,.935,"Four per group uses fewer plates",size=25,weight="bold",color="#172f39")
fig.text(.075,.89,"48 parts  /  3% independent defect probability  /  12 usable wells per plate",size=12,color="#536369")

teal,orange = "#007a73","#bc5326"
axes = fig.subplots(1,2,gridspec_kw={"width_ratios":[1,1.25]})
fig.subplots_adjust(left=.08,right=.965,top=.72,bottom=.23,wspace=.27)
ax, bx = axes
ax.set_title("Expected plates per batch",loc="left",fontsize=14,weight="bold",pad=22)
x = list(plans)
ax.plot(x,[plans[k]["mean_plates"] for k in x],color="#71858e",linewidth=1.6,marker=".",zorder=2)
for k,color,offset in [(4,teal,(-1,23)),(6,orange,(24,8))]:
    y = plans[k]["mean_plates"]
    ax.scatter([k],[y],s=72,color=color,zorder=3,edgecolors="white",linewidths=1)
    ax.annotate(f"k={k}",(k,y),xytext=offset,textcoords="offset points",color=color,weight="bold",
                ha="center",arrowprops={"arrowstyle":"-","color":color})
ax.set(xticks=[1,4,8,12,16,20,24],xlabel="Group size k (parts)",ylim=(1.55,4.15))
ax.set_yticks([2,2.5,3,3.5,4])
ax.grid(axis="y",color="#dce3e4",linewidth=.8,zorder=0)

bx.set_title("Chance of needing each total plate count",loc="left",fontsize=14,weight="bold",pad=22)
for offset,k,color in [(-.17,4,teal),(.17,6,orange)]:
    row = plans[k]
    den = int(row["pmf_denominator"])
    counts = {i:int(w)/den for i,w in row["total_plate_counts"]}
    bx.bar([i+offset for i in range(1,6)],[counts.get(i,0) for i in range(1,6)],
           width=.30,color=color,label=f"k={k}",zorder=2)
bx.set(xticks=range(1,6),ylim=(0,.86),xlabel="Total plates, including one first-round plate")
bx.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
bx.legend(ncols=2,loc="upper right",frameon=False)
bx.axvline(2.5,lw=1,ls="--",color="#859398")
bx.text(2.65,.60,"3+ total plates\nexceed one retest plate",size=9,color="#4d6068")
bx.grid(axis="y",color="#dce3e4",linewidth=.8,zorder=0)
fig.text(.08,.105,"Retest overflow",weight="bold",size=12,color="#172f39")
fig.text(.255,.105,"4.02%  at k=4",color=teal,size=12,weight="bold")
fig.text(.472,.105,"13.55%  at k=6",color=orange,size=12,weight="bold")
fig.text(.08,.055,"Both plans start one plate. Stage-two plates are counted only after the first-round result is known.",color="#536369",size=10)
fig.savefig(BASE/"plate-distribution.png",dpi=155)
