"""Plot the two supplied position patterns and the exact overflow comparison."""
import json
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

base = Path("evidence")
report = json.loads((base/"spatial-results.json").read_text())
fig = plt.figure(figsize=(10.4, 6.0), facecolor="#ffffff")
fig.text(.06,.925,"Same defect rate, different retest loads",fontsize=23,weight="bold",color="#172f39")
fig.text(.06,.875,"48 parts per batch   /   8 groups of 6   /   12 wells per plate",fontsize=12,color="#445b62")
ax = fig.add_axes([.18,.63,.73,.15])
for i in range(8):
    ax.axvspan(i*6-.5, i*6+5.5, color="#deecec" if i%2==0 else "#f3f6f6", lw=0)
for y,name in [(1,"adjacent"),(0,"spaced")]:
    mask = int(report["batch_samples_hex"][name][0], 16)
    flags = [bool(mask & (1 << (47-i))) for i in range(48)]
    for flag,color in [(False,"#a0b0b4"),(True,"#b94f28")]:
        ax.scatter([i for i,v in enumerate(flags) if v==flag],[y]*flags.count(flag),
                   s=35 if flag else 14, color=color, marker="s" if flag else "o")
ax.set(xlim=(-.5,47.5),ylim=(-.6,1.6),yticks=[1,0],yticklabels=["Adjacent","Spaced"],xticks=[])
ax.tick_params(length=0,pad=10)
for spine in ax.spines.values():
    spine.set_visible(False)
fig.text(.18,.590,"One input arrangement per series. Squares mark defects. Shading separates the eight groups.",fontsize=9.5,color="#445b62")
bx = fig.add_axes([.26,.17,.65,.32])
p = report["series"]
def risk(record):
    return float(Fraction(int(record["overflow_count"]),int(record["pmf_denominator"])))
values = [risk(p["adjacent"]["observed"]["plans"][0]),risk(report["plans"][0]),
          risk(p["adjacent"]["permuted"]["plans"][0]),risk(p["spaced"]["observed"]["plans"][0])]
labels = ["Adjacent, 48 shifts","Independent items","Uniformly reorder 3 defects","Spaced, 48 shifts"]
for y,v in enumerate(values):
    color = ["#007a73","#69858d","#69858d","#b94f28"][y]
    bx.hlines(y,0,v,color=color,lw=3)
    bx.scatter(v,y,color=color,s=58,zorder=3)
    bx.annotate(f"{v:.2%}".replace(".00%","%"),(v,y),xytext=(8,0),textcoords="offset points",va="center",color=color,weight="bold")
bx.set(yticks=range(4),yticklabels=labels,xlim=(-.025,1.13),ylim=(3.6,-.6),xticks=[0,.25,.5,.75,1])
bx.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
bx.grid(axis="x",color="#dce3e4",lw=.7)
bx.tick_params(length=0,pad=6)
for spine in bx.spines.values():
    spine.set_visible(False)
bx.set_xlabel("Probability that more than 12 retest wells are needed",labelpad=10)
fig.text(.06,.044,"Every position is defective in exactly 3 of 48 cyclic shifts in each observed series.",fontsize=10,color="#445b62")
fig.savefig(base/"spatial-risk.png",dpi=145)
