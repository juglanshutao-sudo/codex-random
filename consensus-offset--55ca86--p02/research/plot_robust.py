"""Plot matched-target median and mean misses for the n=5 held-out study."""
import csv
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

with Path(sys.argv[1]).open() as source:
    data=list(csv.DictReader(source))
fig,ax=plt.subplots(figsize=(7.5,3.6))
groups=[("normal","Normal"),("laplace","Laplace"),("three_point","Three-point")]
methods=[("mean_in","Mean (both rules)","#273e53",-0.2,"s"),
         ("median_in","Median, all labs","#26735e",0,"o"),
         ("median_out","Median, leave one out","#be6436",0.2,"D")]
for m,label,color,offset,marker in methods:
    rows=[next(r for r in data if r["family"]==f and r["n"]=="5" and r["k"]=="1" and
               r["group"]=="shifted" and r["method"]==m) for f,_ in groups]
    ax.errorbar([i+offset for i in range(3)],[float(r["rate"]) for r in rows],
                yerr=[1.96*float(r["mcse_conditional"]) for r in rows],fmt=marker,
                color=color,capsize=3,label=label)
ax.set_xticks(range(3),[l for _,l in groups]); ax.set_xlim(-.5,2.5); ax.set_ylim(0,.54)
ax.yaxis.set_major_formatter(PercentFormatter(1)); ax.set_ylabel("Missed shifted lab")
ax.set_title("One shifted lab among five",loc="left",weight="bold")
ax.grid(axis="y",alpha=.2); ax.spines[["top","right"]].set_visible(False)
ax.legend(loc="lower left",ncol=3,fontsize=9,frameon=False)
fig.text(.13,.06,"15,000 calibration and 15,000 held-out rounds per noise model. Target null rate 5%.\nBars show ±1.96 MCSE conditional on the estimated cutoffs.",fontsize=9)
fig.subplots_adjust(bottom=.27,left=.13,right=.98,top=.88)
fig.savefig(sys.argv[2],dpi=165)
