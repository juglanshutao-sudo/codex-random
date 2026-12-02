"""Optional static figure from the exported wrong-peak diagnostic."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    case = Path("examples/diagnosed")
    data = json.loads((case/"comparison.json").read_text())
    spectrum = np.genfromtxt(case/"periodogram.csv",delimiter=",",names=True)
    window = np.genfromtxt(case/"window.csv",delimiter=",",names=True)
    fig,axes = plt.subplots(2,1,figsize=(8,5.8),layout="constrained")
    fig.suptitle("A reflected frequency wins in one noisy trial",fontsize=17,ha="left",x=.085)
    ax = axes[0]
    ax.plot(spectrum["cycles_per_day"],spectrum["power"],c="#1b343f",lw=1.45)
    for name,color,label,offset in (("model_a","#a03e14","Selected  0.2775",(-8,6)),
                                    ("model_b","#006f73","Injected  0.7300",(8,6))):
        model = data[name]
        f,p = model["cycles_per_day"],model["power"]
        ax.scatter(f,p,c=color,s=32,zorder=4)
        ax.annotate(label,(f,p),xytext=offset,textcoords="offset points",
                    ha="right" if offset[0]<0 else "left",color=color,fontsize=10)
    ax.set(xlim=(.1,.9),ylim=(0,.4),xlabel="Model frequency (cycles/day)",ylabel="Explained variance")
    ax = axes[1]
    ax.plot(window["offset_cycles_per_day"],window["window_power"],c="#315f75",lw=1.45)
    w = data["window_at_one_cycle_per_day"]
    ax.scatter([1],[w],c="#315f75",s=30,zorder=4)
    ax.annotate(f"Daily window power  {w:.3f}",(1,w),xytext=(8,7),
                textcoords="offset points",color="#315f75",fontsize=10)
    ax.set(xlim=(0,1.5),ylim=(0,1.05),xlabel="Window frequency offset (cycles/day)",ylabel="Window power")
    for ax in axes:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",color="#cdd5d7",lw=.65)
        ax.set_axisbelow(True)
        ax.tick_params(colors="#334249",labelsize=9)
    fig.savefig(args.out,dpi=150)


if __name__ == "__main__":
    main()
