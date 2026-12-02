"""Render the experiment's two diagnostic panels. Requires matplotlib."""
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

folder=Path(__file__).parent/"evidence"
def read(name):
    with (folder/name).open(encoding="utf-8") as source:
        return list(csv.DictReader(source))

profiles=read("profiles.csv")
data=read("thresholds.csv")
fig,(a,b)=plt.subplots(1,2,figsize=(11,4.4),layout="constrained")
for n,c in ((24,"#9c391e"),(48,"#256c75"),(96,"#463b77")):
    r=[v for v in profiles if v["mean"]=="24/5" and int(v["n"])==n]
    a.plot([float(Fraction(v["h"])) for v in r],[float(v["poisson_max_abs"])*100 for v in r],
           "o-",label=f"{n} items",color=c)
a.set(xlabel="Concentration h",ylabel="Largest absolute error (percentage points)",
      title="Poisson error at fixed mean 4.8",xticks=[0,.25,.5,.75,1])
a.legend(frameon=False)
ex=[v for v in data if v["n"]=="24" and v["mean"]=="24/5" and v["h"]=="1" and int(v["k"])<=11]
for key,label,c,style in (("exact","Exact","#18242b","o-"),("poisson","Poisson","#9c391e","s--"),
                          ("normal_cc","Normal, continuity corrected","#256c75","^:")):
    b.plot([int(v["k"]) for v in ex],[float(v[key])*100 for v in ex],style,label=label,color=c)
b.set(title="Twenty-four items, six exposed (h = 1)",xlabel="Threshold k (failures)",ylabel="P(X ≥ k), %")
b.legend(frameon=False,fontsize=9)
for ax in (a,b):
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y",alpha=.2)
fig.savefig(folder/"tail-risk.png",dpi=150)
