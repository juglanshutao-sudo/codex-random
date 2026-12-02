"""Optional figure builder. python chart.py examples evidence/experiment.png"""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from slope import Learner, greedy, rollout

def render(data, dest):
    models=[Learner.load(data/f"SARSA.{seed}.json") for seed in (11,29,47)]
    fig,axs=plt.subplots(2,2,figsize=(11.2,7.7),layout="constrained")
    fig.suptitle("Borrow the slope   /   Mountain Car field notes",fontsize=20,ha="left",x=.02)
    ax=axs[0,0]
    for a,color in zip(models,["#174953","#d66b30","#687a37"]):
        h=[r["steps"] for r in a.history]
        ax.plot(range(10,len(h)+1),[sum(h[i-10:i])/10 for i in range(10,len(h)+1)],color=color,label=str(a.seed))
    ax.set(title="A   Acquisition",xlabel="Training episode",ylabel="Steps, moving mean of 10")
    ax.legend(title="Seed",ncols=3,fontsize=8)
    ax=axs[0,1]
    palette=["#c46540","#f0dfad","#336778"]
    def action(x,v):
        return greedy(models[0].values(models[0].tiles((x,v))))
    ax.imshow([[action(-1.2+(i+.5)*1.8/120,-.07+(j+.5)*.14/72) for i in range(120)]
               for j in range(72)],extent=(-1.2,.6,-.07,.07),aspect="auto",origin="lower",
               cmap=ListedColormap(palette),vmin=0,vmax=2,interpolation="nearest")
    ax.set(title="B   Frozen policy / seed 11",xlabel="Position",ylabel="Velocity")
    ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(palette,["Left","Coast","Right"])],loc="lower center",ncols=3,fontsize=8)
    ax=axs[1,0]
    for cond,ls in [("standard","-"),("headwind","--")]:
        for rule,color in [("learned","#174953"),("momentum","#d66b30")]:
            rows=rollout(models[0],-.5,cond,rule)
            ax.plot([0]+[r["step"] for r in rows],[-.5]+[r["next_x"] for r in rows],
                    ls=ls,color=color,label=f"{rule} / {cond}")
    ax.axhline(.5,color="#666",lw=.6)
    ax.set(title="C   Excursions from rest at x = -0.50",xlabel="Step",ylabel="Position")
    ax.legend(fontsize=7,ncols=2)
    ax=axs[1,1]
    with (data/"summary.csv").open() as f:
        table=list(csv.DictReader(f))
    for k,cond in enumerate(["standard","headwind"]):
        for j,(name,color) in enumerate([("SARSA","#174953"),("momentum","#d66b30"),("zero-feedback","#99927f")]):
            vals=[float(r["mean_capped"]) for r in table if r["condition"]==cond and r["policy"]==name]
            xpos=k+(j-1)*.23
            ax.bar(xpos,sum(vals)/len(vals),color=color,width=.19,label=name if k==0 else None)
            ax.scatter([xpos+.036*(i-1) for i in range(len(vals))],vals,color="black",s=12)
    ax.set(title="D   Held-out starts / 24 per seed",ylabel="Steps (timeouts count as 200)",xticks=[0,1],xticklabels=["Standard","Headwind"],ylim=(0,220))
    ax.legend(loc="lower center",fontsize=7,ncols=3)
    for ax in axs.flat:
        ax.spines[["top","right"]].set_visible(False)
        ax.title.set_ha("left")
        ax.title.set_x(0)
    fig.savefig(dest,dpi=135)
    plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("dest",type=Path)
    a=p.parse_args()
    render(a.data,a.dest)
