"""Draw four comparable maps from the saved experiment CSV, without rerunning remapping."""
import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize
from experiment import edges


def plot(indir, dest, name):
    with (indir/"cells.csv").open() as handle:
        rows = [r for r in csv.DictReader(handle) if r["case"]==name]
    if not rows:
        raise ValueError(f"case {name!r} missing from {indir}")
    spec = json.loads((indir/"conditions.json").read_text())[name]
    nx,ny = spec["target_shape"]
    x = spec["west"] + 12*np.array(edges(nx,spec["shift"],*spec["crop"]))
    v = np.array(edges(ny,-spec["shift"]))
    s,n = np.sin(np.deg2rad([spec["south"],spec["north"]]))
    y = np.rad2deg(np.arcsin(s+v*(n-s)))
    def field(name):
        return np.array([float(r[name]) for r in rows]).reshape(ny,nx)
    area = field("area_m2")
    actual = 1000*field("truth_m3")/area
    predicted = 1000*field("volume_m3")/area
    error = predicted-actual
    span = 1000*(field("upper_m3")-field("lower_m3"))/area
    shared = Normalize(0,max(1,np.max(actual),np.max(predicted)))
    symmetric = max(np.max(abs(error)),.01)
    panels = [
        (actual,"Resolved coastline","Blues",shared),
        (predicted,"Uniform wet support","Blues",shared),
        (error,"Estimated minus resolved","RdBu_r",Normalize(-symmetric,symmetric)),
        (span,"Feasible depth interval width","YlGn",Normalize(0,max(1,np.max(span)))),
    ]
    fig,axes = plt.subplots(2,2,figsize=(10,7.3),layout="constrained")
    fig.suptitle("Coastal rain on a shifted grid",fontsize=19,fontweight="bold")
    for ax,(values,title,palette,norm) in zip(axes.flat,panels):
        mesh = ax.pcolormesh(x,y,values,cmap=palette,norm=norm,edgecolors="white",linewidth=.5)
        ax.set_title(title,loc="left",fontsize=12)
        ax.set_ylabel("Latitude (°N)")
        ax.set_xticks([174,177,180,183,186],["174°E","177°E","180°","177°W","174°W"])
        ax.set_xlim(x[0],x[-1])
        fig.colorbar(mesh,ax=ax,label="Whole-cell equivalent depth (mm)",shrink=.83)
    fig.savefig(dest,dpi=140,metadata={"Title":f"Coastal Rain Ledger: {name}"})
    plt.close(fig)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--case",default="mid-rise-offset-step")
    args = parser.parse_args()
    plot(args.data,args.out,args.case)
