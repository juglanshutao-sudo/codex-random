"""Optional figure renderer. Requires Matplotlib; input comes from study.py."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("means",type=Path)
p.add_argument("output",type=Path)
args=p.parse_args()
with args.means.open() as f:
    rows=list(csv.DictReader(f))
fig,axes=plt.subplots(1,2,figsize=(10.6,4.9),layout="constrained")
fig.suptitle("What repeated words cost a local index",x=.015,ha="left",size=18,weight="bold")
colors={"winnow":"#176782","threshold":"#ac5c28","periodic":"#3c7c59","all":"#514c60"}
for method,color in colors.items():
    group=[r for r in rows if r["method"]==method and r["bits"]=="64"]
    x=[100*float(r["repetition"]) for r in group]
    for ax,key in zip(axes,("anchors_per_1000_tokens","verified")):
        y=[float(r[key]) for r in group]
        ax.plot(x,y,marker="o",ms=4,color=color,label=method,lw=2 if method=="winnow" else 1.4)
for ax,title,ylabel in zip(axes,("Index size","Verified position pairs"),("Anchors per 1,000 tokens","Pairs per document comparison")):
    ax.set(title=title,ylabel=ylabel,xlabel="Probability of the common word (%)")
    ax.grid(axis="y",alpha=.25)
    ax.spines[["top","right"]].set_visible(False)
axes[1].ticklabel_format(axis="y",style="plain")
axes[1].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y,_: f"{y/1e6:.1f}M" if y else "0"))
axes[0].legend(ncol=2,frameon=False,fontsize=9,loc="upper left",bbox_to_anchor=(0,.88))
fig.text(.015,-.055,"Two independent 1,024-token documents per seed  ·  16 seeds  ·  k = 3, w = 7  ·  64-bit hashes",fontsize=9)
with args.output.open("xb") as f:
    fig.savefig(f,format="png",dpi=145,bbox_inches="tight")
