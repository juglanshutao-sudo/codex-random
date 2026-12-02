"""Draw the original fixture's measurements from a successfully replayed bundle."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from replay import audit
from thinwitness import decode

source, result = ROOT/"examples/typeproof.pbm", ROOT/"evidence/result"
report, frame = audit(source,result,(1,0))
im = decode(source.read_bytes())
original = np.array([[im.pixels[i] for i in row] for row in im.rows()])
deletion = np.array([[{".":0,"#":1,"x":2}[p] for p in line] for line in frame.splitlines()])
out = decode((result/"skeleton.pbm").read_bytes())
final = np.array([[out.pixels[i] for i in row] for row in out.rows()])

fig, axes = plt.subplots(1,3,figsize=(12,3.1),layout="constrained")
cmap = ListedColormap(["#f1f3ef","#1c3136","#c25a34"])
for ax,grid,title,caption in zip(axes,[original,deletion,final],
        ["Input","First parallel phase","Skeleton"],
        ["93 foreground pixels","35 deleted pixels in orange","38 pixels · 2 components · 2 holes"]):
    ax.imshow(grid,interpolation="nearest",cmap=cmap,vmin=0,vmax=2)
    ax.set_title(title,loc="left",fontweight="bold",fontsize=13,pad=8)
    ax.set_xlabel(caption,fontsize=10)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values(): spine.set_visible(False)
fig.savefig(ROOT/"evidence/typeproof.png",dpi=150,metadata={"Software":"Thin Witness"})
