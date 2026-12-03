"""Optional: regenerate the diagram from saved JSON (matplotlib 3.10.8)."""
import json
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

base = Path(__file__).resolve().parent / "evidence"
case = json.loads((base/"demo.json").read_text())
fig,axes = plt.subplots(1,2,figsize=(7.8,4.6))
colors = LinearSegmentedColormap.from_list("counts",["#f4f2ec","#a0c7bf","#236c64"])
for ax,key in zip(axes,("minimum","maximum")):
    endpoint = case[key]
    data = endpoint["table"]
    ax.imshow(data,vmin=0,vmax=2,cmap=colors)
    for r,row in enumerate(data):
        for c,value in enumerate(row):
            ax.text(c,r,str(value),ha="center",va="center",fontsize=17,
                    fontweight="bold" if r==c else "normal",color="white" if value==2 else "#173932")
    ax.set_xticks(range(3),case["labels"])
    ax.set_yticks(range(3),case["labels"])
    ax.set_xlabel("Predicted class")
    ax.set_title(f"{key.title()} accuracy   {endpoint['accuracy']}",fontsize=13,pad=10)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0,pad=5)
axes[0].set_ylabel("Actual class")
fig.suptitle("Two feasible pairings of the same six records",fontsize=17,fontweight="bold",y=.97)
fig.text(.5,.05,"Both tables have row totals (3, 2, 1), column totals (2, 2, 2), and routine → refer fixed at zero.",
         ha="center",size=9)
fig.subplots_adjust(top=.80,bottom=.23,wspace=.52,left=.12,right=.98)
fig.savefig(base/"witnesses.png",dpi=155,facecolor="white")
