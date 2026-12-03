"""Plot held-out usable counts for nominal and mis-specified propagation speed."""
import csv
from pathlib import Path
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def draw(directory):
    with (directory/"coverage.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["method"]=="least_squares" and r["layout"]=="selected"]
    fig, axes = plt.subplots(1,2,figsize=(9,4.1))
    fig.subplots_adjust(left=.13,right=.95,top=.72,bottom=.22,wspace=.48)
    fig.text(.075,.92,"A 100 mm third port under speed and placement error",size=16,weight="bold")
    fig.text(.075,.84,"Usable frequency bins out of 256  ·  all three channels  ·  solver assumes 343 m/s and zero offset",size=9)
    for ax, term, name in zip(axes,("absorber","rigid"),("Absorbing termination","Rigid termination")):
        a = np.zeros((3,3),dtype=int)
        for r in rows:
            if r["termination"]==term:
                i = (338,343,348).index(int(r["true_speed_m_s"]))
                j = (-.5,0,.5).index(float(r["third_offset_mm"]))
                a[i,j]=int(r["pass_bins"])
        ax.imshow(a,cmap="Blues",vmin=0,vmax=256,aspect="auto")
        for i,j in np.ndindex(a.shape):
            ax.text(j,i,str(a[i,j]),ha="center",va="center",color="white" if a[i,j]>150 else "#132c41",
                    weight="bold",fontsize=12)
        ax.set_xticks([0,1,2],["−0.5","0","+0.5"])
        ax.set_yticks([0,1,2],["338","343","348"])
        ax.set_xlabel("Third port offset (mm)")
        ax.set_ylabel("True speed (m/s)")
        ax.set_title(name,loc="left",fontsize=11)
        ax.spines[:].set_visible(False)
    fig.text(.075,.045,"Each bin passes when the 35th of 36 sorted absolute reflection errors is below 0.05.",fontsize=9)
    fig.savefig(directory/"offset-errors.png",dpi=160,facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,nargs="?",default=Path("results/placement"))
    draw(parser.parse_args().directory)
