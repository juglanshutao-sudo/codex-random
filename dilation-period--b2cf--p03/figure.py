"""Optional: regenerate the static period map from the saved certificates."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from triangles import MOVES

rows={(r["grid"],r["case"]):r for r in map(json.loads,Path("evidence/cases.jsonl").read_text().splitlines())}
labels=["collapse","full","integral","degenerate"]
colors=["#94daba","#eadfce","#a6cce6","#e9a7ad"]
fig, ax = plt.subplots(figsize=(10,5.6))
fig.subplots_adjust(left=.09,right=.985,top=.82,bottom=.20)
data=[[labels.index(rows[d,m]["label"]) for m in MOVES] for d in range(2,13)]
ax.imshow(data,aspect="auto",cmap=ListedColormap(colors),vmin=0,vmax=3)
for i,d in enumerate(range(2,13)):
    for j,m in enumerate(MOVES):
        ax.text(j,i,str(rows[d,m].get("period","—")),ha="center",va="center",fontsize=9)
ax.set_xticks(range(12),MOVES)
ax.set_yticks(range(11),range(2,13))
ax.set_ylabel("Starting denominator D")
ax.set_xticks([i-.5 for i in range(1,12)],minor=True)
ax.set_yticks([i-.5 for i in range(1,11)],minor=True)
ax.grid(which="minor",color="white",linewidth=1)
ax.tick_params(which="both",length=0)
for s in ax.spines.values():
    s.set_visible(False)
fig.text(.09,.935,"Minimum period after moving one vertex",fontsize=19,fontweight="bold")
fig.text(.09,.875,"Each column moves one coordinate by 1/D. The cell gives the certified period.",fontsize=11)
fig.legend([Patch(color=c) for c in colors],["Complete collapse","Full period","Integral triangle","Collinear"],
           loc="lower center",ncol=4,frameon=False,bbox_to_anchor=(.52,.04))
fig.savefig("evidence/periods.png",dpi=140,facecolor="white")
