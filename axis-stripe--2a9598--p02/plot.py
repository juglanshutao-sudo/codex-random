"""Render the checked CSVs. Call with an evidence directory."""
import csv
from pathlib import Path
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS={"point":"#34445b","line-x":"#b94e29","line-y":"#008173"}
NAMES={"point":"Point","line-x":"X lines","line-y":"Y lines"}

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def render(out):
    data=[r for r in read(out/"summary.csv") if r["n"]=="31"]
    traces=[r for r in read(out/"traces.csv") if r["n"]=="31" and r["case"]=="mesh-8"]
    fig,axs=plt.subplots(1,3,figsize=(13,4.5),layout="constrained")
    fig.suptitle("Axis Stripe   /   finite-grid relaxation",fontsize=17,fontweight="bold")
    for method,color in COLORS.items():
        args=dict(color=color,label=NAMES[method],lw=2,marker="o",ms=5)
        mesh=[r for r in data if r["method"]==method and r["case"].startswith("mesh")]
        axs[0].plot([float(r["stretch"]) for r in mesh],[float(r["exact_high"]) for r in mesh],**args)
        rot=[r for r in data if r["method"]==method and r["case"].startswith("tensor")]
        axs[1].plot([float(r["angle"]) for r in rot],[float(r["sampled_high"]) for r in rot],**args)
        curve=[r for r in traces if r["method"]==method]
        axs[2].plot([float(r["arithmetic"])/1e6 for r in curve],
                    [float(r["error_ratio"]) for r in curve],**args)
    axs[0].set(xlabel="Mesh step ratio   hy/hx",ylabel="Exact worst high-mode gain",xticks=[1,4,8],ylim=(.25,1.05))
    axs[1].set(xlabel="Material major-axis angle (degrees)",ylabel="Largest probed high-mode gain",xticks=[0,22.5,45,90],ylim=(.25,1.05))
    axs[2].set(xlabel="Modeled arithmetic (million operations)",ylabel="Relative mixed error",yscale="log",xscale="symlog",xlim=(0,None))
    axs[2].axhline(.1,color="#878787",lw=1,ls="--")
    for ax,t in zip(axs,("Grid stretching","Rotated material, 64:1","Cost to reach 10% error")):
        ax.set_title(t,loc="left",fontsize=12,fontweight="bold")
        ax.grid(alpha=.15);ax.spines[["right","top"]].set_visible(False)
    axs[0].legend(frameon=False)
    fig.savefig(out/"comparison.png",dpi=170)
    plt.close(fig)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory",type=Path,nargs="?",default=Path("evidence"))
    render(ap.parse_args().directory)
