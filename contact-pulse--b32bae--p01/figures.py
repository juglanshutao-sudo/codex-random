"""Render the saved joint residual surfaces, profiles and first paired trial."""
import csv
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from inverse import CUT

COLORS = ["#125e67","#368a88","#79b3a3","#b9d7b5","#e3edd2","#f3f3e8"]
INK = "#20323b"
HIGHLIGHT = "#a84025"
UNITS = "10⁻³ m² K/W"


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def render(out):
    c = json.loads((out/"config.json").read_text())
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.labelcolor":INK,"text.color":INK,"axes.edgecolor":"#9da9a6",
                         "axes.titlelocation":"left","axes.titlesize":12,"figure.facecolor":"#fcfcf7",
                         "axes.facecolor":"#fcfcf7","savefig.facecolor":"#fcfcf7"})
    fig, axes = plt.subplots(2,2,figsize=(10,8))
    fig.subplots_adjust(top=.85,bottom=.13,wspace=.28,hspace=.37,right=.86)
    fig.text(.125,.94,"Where the two resistances can trade places",size=21,weight="bold")
    fig.text(.125,.897,"Joint weighted residuals · one noise realization · same measurement budget",size=12)
    keys = ["same_plateau","cross_plateau","same_transient","cross_transient"]
    labels = ["Heated side  /  equilibrium","Across joint  /  equilibrium",
              "Heated side  /  heating trace","Across joint  /  heating trace"]
    cmap = ListedColormap(COLORS)
    bounds = [0,1,3.84,9,25,100,1000000]
    for ax,key,label in zip(axes.flat,keys,labels):
        vals = np.genfromtxt(out/(key+"_surface.csv"),delimiter=",",skip_header=1)
        rx = np.unique(vals[:,0])*1000
        by = np.unique(vals[:,1])*1000
        zz = vals[:,2].reshape(len(rx),len(by)).T.clip(0,bounds[-1])
        plot = ax.pcolormesh(rx,by,zz,cmap=cmap,norm=BoundaryNorm(bounds,cmap.N),shading="auto",
                             rasterized=True)
        ax.contour(rx,by,zz,levels=[CUT if key=="same_plateau" else 5.991],colors=[INK],linewidths=1.3)
        p = np.genfromtxt(out/(key+"_profile.csv"),delimiter=",",skip_header=1)
        ax.plot(p[:,0]*1000,p[:,1]*1000,color=HIGHLIGHT,lw=1,ls="--")
        ax.scatter([c["R_m2K_W"]*1000],[c["B_m2K_W"]*1000],marker="+",s=65,color="#080b0f",zorder=5)
        ax.set(xlim=(0,rx[-1]),ylim=(0,by[-1]),xlabel=f"Contact R  ({UNITS})",
               ylabel=f"Boundary B  ({UNITS})",title=label)
    cb = fig.colorbar(plot,cax=fig.add_axes([.90,.24,.017,.49]),ticks=[0,1,3.84,9,25,100])
    cb.set_label("Increase in χ²")
    fig.text(.125,.035,"Outline: 95% reference (heated-side equilibrium 1 df; others 2 df)     Dashed: best B at fixed R     +  generating pair",size=10)
    fig.savefig(out/"joint_residuals.png",dpi=160)
    plt.close(fig)

    fig,ax = plt.subplots(1,2,figsize=(12,4.9))
    fig.subplots_adjust(top=.77,bottom=.20,wspace=.30)
    fig.text(.125,.915,"What the observations resolve",size=21,weight="bold")
    fig.text(.125,.846,"Single paired trial at the design flux · temperatures above ambient",size=12)
    records = read(out/"observations.csv")
    for side,col in [("same","#2e6f87"),("cross","#ae512f")]:
        for stage,style in [("plateau",":"),("transient","-")]:
            p = np.genfromtxt(out/(side+"_"+stage+"_profile.csv"),delimiter=",",skip_header=1)
            ax[0].plot(p[:,0]*1000,p[:,2],style,color=col,lw=2,label=f"{side} / {stage}")
        rr = [v for v in records if v["regime"]=="design" and v["replicate"]=="0"
              and v["side"]==side and v["stage"]=="transient"]
        ts = [float(v["time_s"]) for v in rr]
        ax[1].plot(ts,[float(v["true2_K"]) for v in rr],color=col,lw=1.4)
        ax[1].scatter(ts,[float(v["probe2_K"]) for v in rr],s=18,color=col,label=f"Probe 2 · {side}")
    ax[0].axhline(CUT,lw=1,color=INK,ls="--",label="95% profile reference")
    ax[0].set(ylim=(-.3,12),xlim=(0,(c["R_m2K_W"]+c["B_m2K_W"])*1120),
              xlabel=f"Contact R  ({UNITS})",ylabel="Profile Δχ²",title="Re-optimized boundary resistance")
    ax[1].set(xscale="log",xlabel="Time after heat step  (s)",ylabel="Temperature rise  (K)",
              title="Observed points and generating curves")
    for a in ax:
        a.legend(frameon=False,fontsize=8)
        a.grid(axis="y",color="#d7ded7",alpha=.55)
    fig.savefig(out/"profile_and_readings.png",dpi=160)
    plt.close(fig)
