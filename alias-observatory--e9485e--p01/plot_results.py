"""Regenerate the two-panel experiment figure from the saved JSON summary."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT=Path(__file__).resolve().parent
base=ROOT/"evidence/v1"
data=json.loads((base/"summary.json").read_text())["conditions"]
plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False})
fig,(left,right)=plt.subplots(1,2,figsize=(10,4.5),gridspec_kw={"wspace":.47})
colors=["#00736e","#c04b2e","#687180","#845921"]
names=["Disagreement","Random","Center","Alternating edges"]
for (key,values),name,color in zip(data["nominal"]["recovery_by_budget"].items(),names,colors):
    left.plot([0,1,2],values,color=color,marker="o",ls="--" if key=="alternating_edges" else "-",label=name)
left.set(xticks=[0,1,2],ylim=(.48,.9),xlabel="Additional measurements",ylabel="Correct frequency recovered",
         title="Nominal nightly window")
left.yaxis.set_major_formatter(PercentFormatter(1,0))
left.legend(frameon=False,fontsize=9)
left.grid(axis="y",alpha=.2)
labels=["Nominal","Narrow","Zero width","Noisy edges"]
for i,(name,d) in enumerate(data.items()):
    m=d["paired_difference"]*100
    lo,hi=[p*100 for p in d["paired_ci95"]]
    right.errorbar(m,i,xerr=[[m-lo],[hi-m]],fmt="o",capsize=3,color=colors[0])
right.axvline(0,color="#828282",linewidth=1)
right.axvline(10,color=colors[1],ls=":",label="Prespecified 10 pp threshold")
right.set(yticks=list(range(4)),yticklabels=labels,xlim=(-6,20),xlabel="Gain over random (percentage points)",
          title="Gain after two measurements")
right.invert_yaxis()
right.legend(frameon=False,fontsize=9,loc="lower center",bbox_to_anchor=(.5,-.33))
fig.suptitle("Follow-up timing under a daily alias",fontsize=15,x=.51)
fig.subplots_adjust(top=.81,bottom=.26)
fig.savefig(base/"recovery.png",dpi=155,bbox_inches="tight",facecolor="white")
