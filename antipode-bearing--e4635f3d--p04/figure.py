"""Render the default study to a print-size PNG from stored measurements."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from geodesy import Geodesic


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path,help="output directory of bearing.py study (default radii/grid)")
    opt=p.parse_args()
    def read(name):
        with (opt.folder/name).open() as f: return list(csv.DictReader(f))
    raw,summary=read("directions.csv"),read("summary.csv")
    rows=[r for r in raw if r["case"]=="north-0.25m" and float(r["radius_m"])==1]
    if not rows: p.error("需要默认 study 中的 1 m 数据")
    blue="#176f80"; rust="#ad4f30"; ink="#142f3d"; gray="#737f83"
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.edgecolor":"#9da9a9",
                         "axes.spines.right":False,"axes.spines.top":False,"text.color":ink,
                         "axes.labelcolor":ink,"xtick.color":ink,"ytick.color":ink,
                         "figure.facecolor":"#faf9f5","axes.facecolor":"#faf9f5"})
    fig=plt.figure(figsize=(11.6,8.2))
    gs=GridSpec(2,2,figure=fig,height_ratios=[1.13,.95],left=.085,right=.968,
                bottom=.12,top=.82,hspace=.70,wspace=.32)
    fig.text(.085,.941,"A metre across the cut",size=26,weight="bold")
    fig.text(.085,.895,"Initial bearing of a shortest WGS84 geodesic near the antipodal parallel",size=13)
    ax=fig.add_subplot(gs[0,0])
    earth=Geodesic()
    p0,p1=(10,0),(-10,179.99)
    route=earth.inverse(p0,p1)
    for az,col,tag in [(route.a1,blue,"Via north"),(route.a2,rust,"Via south")]:
        line=[earth.direct(p0,az,route.s*k/240)[0] for k in range(241)]
        ax.plot([p[1] for p in line],[p[0] for p in line],color=col,lw=2.6,label=tag)
    ax.scatter([0,179.99],[10,-10],s=32,color=ink,zorder=4)
    ax.set(xticks=[0,60,120,180],yticks=[-90,-45,0,45,90],xlim=(-4,184),ylim=(-96,96),
           xlabel="Longitude (°E)",ylabel="Latitude (°N)")
    ax.legend(loc="center",frameon=False,ncol=1)
    ax.set_title("Two equal-length routes at exact symmetry",loc="left",weight="bold",size=11,pad=11)
    ax=fig.add_subplot(gs[0,1])
    for relation,col,label in [("same",blue,"Same branch"),("flip",rust,"Other branch")]:
        pts=[r for r in rows if r["relation"]==relation]
        ax.scatter([float(r["direction_deg"]) for r in pts],[float(r["moved_azi1_deg"]) for r in pts],
                   color=col,s=24,label=label)
    ax.set(xlim=(-7,359),ylim=(-12,192),xticks=[0,90,180,270],xticklabels=["N","E","S","W"],
           yticks=[0,45,90,135,180],xlabel="Direction of 1 m endpoint displacement",
           ylabel="New departure bearing (°)")
    ax.legend(frameon=False,loc="center",fontsize=9)
    ax.set_title("Moving from 0.25 m north of the cut",loc="left",weight="bold",size=11,pad=11)
    ax=fig.add_subplot(gs[1,:])
    box=ax.get_position()
    ax.set_position([.175,box.y0,box.x1-.175,box.height])
    choose=[("ordinary-WGS84","Ordinary WGS84"),("north-100m","100 m from cut"),
            ("outside-cut","Outside cut segment"),("edge-0.25m","Near cut tip"),("north-0.25m","Inside cut segment")]
    for y,(case,name) in enumerate(choose):
        cell=next(r for r in summary if r["case"]==case and float(r["radius_m"])==1)
        x1,x2=map(float,(cell["all_q90_lin_error_deg"],cell["all_q90_sphere_error_deg"]))
        ax.plot([x1,x2],[y,y],c="#c5cdca",lw=2,zorder=0)
        ax.scatter(x1,y,s=50,color=blue,label="Reduced-length linearization" if y==0 else None)
        ax.scatter(x2,y,s=44,facecolors="none",edgecolors=rust,marker="D",lw=1.7,label="Spherical inverse" if y==0 else None)
    ax.set(xscale="log",xlim=(2e-13,800),yticks=range(len(choose)),yticklabels=[v[1] for v in choose],
           xlabel="90th percentile of absolute circular prediction error (degrees; all 32 directions)")
    ax.set_ylim(4.55,-.8)
    ax.legend(loc="lower left",frameon=False,fontsize=9)
    ax.set_title("Prediction error at the same 1 m perturbation",loc="left",weight="bold",size=11,pad=12)
    for ax in fig.axes:
        ax.grid(True,color="#d8dcd7",lw=.6,alpha=.8)
        ax.set_axisbelow(True)
    fig.text(.085,.031,"WGS84   ·   Fixed start 10°N, 0°E for cut cases   ·   Finite, equally spaced directions; shares depend on angular sampling.",size=9,color=gray)
    fig.savefig(opt.folder/"bearing-study.png",dpi=160)
    plt.close(fig)

if __name__=="__main__":
    main()
