"""Optional figure reproduction with matplotlib. Core tools use only the stdlib."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root/"evidence"/"summary.csv").open() as f:
    data = {(r["regime"],r["method"]):r for r in csv.DictReader(f)}
names = ["A_to_B","B_to_A","no_switch","rare_B_only","confounded"]
labels = ["A → B","B → A","No switching","Rare B-only¹","Confounded"]
fig,(ax,bx) = plt.subplots(1,2,figsize=(10,4.4),gridspec_kw={"width_ratios":[1.35,1]})
for i,key in enumerate(names):
    r = data[key,"exposure"]
    lo,m,hi = map(float,[r["lo95"],r["saving"],r["hi95"]])
    ax.errorbar(m,i,xerr=[[m-lo],[hi-m]],fmt='o',capsize=3,color="#007461" if m>=0 else "#ac483d")
    bx.scatter(float(r["fill"])*100,i,marker="o",color="#27607c",label="Any sale" if i==0 else None)
    bx.scatter(float(r["first_fill"])*100,i,marker="D",color="#a35c27",label="First choice" if i==0 else None)
    bx.plot([float(r["first_fill"])*100,float(r["fill"])*100],[i,i],color="#ababab",zorder=0)
ax.axvline(0,color="#aaa",lw=1)
for a in (ax,bx):
    a.set_yticks(range(len(labels)),labels if a==ax else [""]*len(labels))
    a.set_ylim(4.6,-.6)
    a.grid(axis="x",alpha=.14)
    a.spines[["right","top","left"]].set_visible(False)
    a.tick_params(axis="y",length=0)
ax.set_title("Cost saved vs. sales-only policy",loc="left")
ax.set_xlabel("cost units per day (paired 95% interval)")
bx.set_title("Fulfillment under estimated orders",loc="left")
bx.set_xlabel("share of intended purchases (%)")
bx.legend(frameon=False,loc="lower center",bbox_to_anchor=(.5,-.43),ncol=2)
fig.suptitle("Two products on an eight-unit shelf",x=.04,ha="left",fontweight="bold",fontsize=16)
fig.subplots_adjust(left=.14,right=.98,top=.79,bottom=.28,wspace=.16)
fig.text(.04,.035,"40 independent repetitions per regime.  ¹32 fits available.   Both-only logs identify neither switching direction.",size=9)
fig.savefig(root/"evidence"/"outcomes.png",dpi=150,facecolor="white")
