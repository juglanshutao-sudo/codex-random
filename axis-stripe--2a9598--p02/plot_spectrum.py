"""Plot distinct finite-grid asymptotic and single-step measures, plus the extremizing stripe."""
import argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from plot import read, COLORS, NAMES


def render(out):
    full=read(out/"spectrum.csv")
    sub=read(out/"subspace.csv")
    fig,axes=plt.subplots(2,2,figsize=(10,8),layout="constrained",
                          gridspec_kw={"height_ratios":[1,1.15]})
    fig.suptitle("Rotating diffusion on a 31 × 31 grid",fontsize=17,fontweight="bold")
    for method,color in COLORS.items():
        subset=[r for r in sub if r["n"]=="31" and r["method"]==method]
        x=[float(r["angle"]) for r in subset]
        axes[0,0].plot(x,[float(r["subspace_norm"]) for r in subset],color=color,
                       label=NAMES[method],ls="-" if method=="point" else "--" if method=="line-y" else "-.",
                       lw=2,marker="o",ms=4)
        spectrum=[r for r in full if r["n"]=="31" and r["method"]==method and r["case"].startswith("tensor-")]
        axes[0,1].plot([float(r["case"].split("-")[1]) for r in spectrum],
                       [float(r["spectral_radius"]) for r in spectrum],color=color,
                       ls="-" if method=="point" else "--" if method=="line-y" else "-.",lw=2,marker="o",ms=4)
    for ax,title,ylabel in zip(axes[0],("One sweep on high-frequency inputs","Repeated sweeps on all frequencies"),
                               ("Largest singular value of TQ","Spectral radius of T")):
        ax.set(xlabel="Major-axis angle (degrees)",ylabel=ylabel,xticks=[0,22.5,45,67.5,90])
        ax.set_title(title,loc="left",fontsize=12,fontweight="bold")
        ax.grid(alpha=.18);ax.spines[["top","right"]].set_visible(False)
    axes[0,0].legend(loc="lower center",frameon=False,ncol=3,fontsize=8)
    with np.load(out/"worst-mix.npz") as data:
        fields=[data["initial"],data["after"]]
    vmax=max(np.abs(fields[0]).max(),np.abs(fields[1]).max())
    for field,ax,title in zip(fields,axes[1],("Worst input for X lines at 45°","After one X-line sweep")):
        img=ax.imshow(field,vmin=-vmax,vmax=vmax,origin="lower",cmap="RdBu_r",interpolation="nearest")
        ax.set_title(title,loc="left",fontsize=12,fontweight="bold")
        ax.set(xlabel="Column index",ylabel="Row index")
    fig.colorbar(img,ax=axes[1,:],shrink=.88,label="Signed error")
    fig.savefig(out/"spectrum-and-stripes.png",dpi=160)
    plt.close(fig)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory",type=Path,nargs="?",default=Path("evidence"))
    render(ap.parse_args().directory)
