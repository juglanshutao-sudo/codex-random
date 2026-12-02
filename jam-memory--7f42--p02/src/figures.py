"""Rasterized scientific figures based on saved conditions and real trajectories."""
from fractions import Fraction

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np


def make_figures(c, summary, folder, engine):
    density = str(Fraction(c["primary_density"]))
    lengths = c["primary_lengths"]
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(len(lengths), 2, figsize=(9, 1+2.3*len(lengths)), squeeze=False,
                             sharex=True, sharey=True, layout="constrained")
    palette = {"slow":"#a63e24", "standard":"#1e6690", "deterministic":"#636962"}
    for i, length in enumerate(lengths):
        for j, window in enumerate(("prefix", "tail")):
            ax = axes[i,j]
            for model, color in palette.items():
                rows = [r for r in summary if (r["length"],r["density"],r["window"],r["model"])
                        == (length,density,window,model)]
                x = [r["horizon"] for r in rows]
                ax.plot(x, [r["mean"] for r in rows], color=color, label=model, marker="o", ms=3)
                ax.fill_between(x,[r["low"] for r in rows],[r["high"] for r in rows],color=color,alpha=.16)
            ax.axhline(0,linewidth=.6,color="black")
            ax.set_xscale("log",base=2)
            ax.set_xticks(c["horizons"], c["horizons"])
            ax.set_title(f"L = {length}   /   " + ("from start" if j==0 else f"final {c['tail']} steps"))
            if j==0:
                ax.set_ylabel("Flow difference")
            if i == len(lengths)-1:
                ax.set_xlabel("End of observation (steps)")
    axes[0,0].legend(frameon=False,fontsize=8)
    fig.suptitle(f"Initialization memory at density {density}  |  evenly spaced minus compact jam",fontsize=13)
    fig.savefig(folder/"memory.png",dpi=155)
    plt.close(fig)

    length = lengths[0]
    steps = min(256,max(c["horizons"]))
    fig, axes = plt.subplots(1,2,figsize=(9,4),sharey=True,layout="constrained")
    cmap = ListedColormap(["#f6f4ec", "#263944"])
    for ax, clustered in zip(axes,(False,True)):
        _, raster = engine.run(length,int(length*Fraction(density)),c["vmax"],steps,c["seed_start"],
                               c["moving_p"],c["stopped_p"],clustered,trace=True)
        ax.imshow(raster>0,aspect="auto",interpolation="nearest",cmap=cmap,vmin=0,vmax=1,
                  extent=(-.5,length-.5,steps+.5,.5))
        ax.set_title("Compact stopped jam" if clustered else "Evenly spaced moving cars")
        ax.set_xlabel("Cell on ring")
    axes[0].set_ylabel("Elapsed steps")
    fig.suptitle(f"Slow-start trajectories  |  L = {length}, seed {c['seed_start']}",fontsize=13)
    fig.savefig(folder/"trajectories.png",dpi=155)
    plt.close(fig)
