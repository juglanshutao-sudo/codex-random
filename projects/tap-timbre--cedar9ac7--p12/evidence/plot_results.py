"""Render the held-out comparison from its machine-readable summaries (optional matplotlib)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

here=Path(__file__).resolve().parent
v1,v3=[json.loads((here/p/"summary.json").read_text()) for p in ("v1","v3")]
fig, (left,right) = plt.subplots(1,2,figsize=(9.3,3.7),width_ratios=(1,1.25),layout="constrained")
cm=np.array(v3["confusion_rows_true_cols_candidate"])
left.imshow(cm/cm.sum(1,keepdims=True),cmap="Blues",vmin=0,vmax=1)
names=[v.title() for v in v3["label_order"]]
left.set(xticks=range(4),yticks=range(4),xticklabels=names,yticklabels=names,xlabel="Top candidate",ylabel="Annotated material")
for (i,j),n in np.ndenumerate(cm):
    left.text(j,i,str(n),ha="center",va="center",color="white" if n/cm[i].sum()>.58 else "#102c46")
left.set_title("Held-out known strikes",loc="left",fontweight="bold")
labels=["Known coverage","Correct among accepted","Unknown rejected"]
for dy,report,color,version in [(-.15,v1,"#c1c9ce","V1"),(.15,v3,"#206f83","V3")]:
    a=[100*report["known_coverage"],100*report["accepted_accuracy"],100*report["unknown_rejected"]/report["unknown_hits"]]
    b=right.barh(np.arange(3)+dy,a,height=.27,color=color,label=version)
    right.bar_label(b,labels=[f"{v:.1f}%" for v in a],padding=3,fontsize=9)
right.set(yticks=range(3),yticklabels=labels,xlim=(0,100),xlabel="Percentage")
right.invert_yaxis()
right.set_title("Abstention trade-off",loc="left",fontweight="bold")
right.legend(loc="upper right",ncol=1,frameon=False,fontsize=8,handlelength=1.5)
right.spines[["top","right"]].set_visible(False)
fig.savefig(here/"held-out.png",dpi=155)
