"""Challenge the meridional-offset rule on short, unique WGS84 geodesics."""
import argparse
import math
from pathlib import Path

from bearing import POSTHOC_MAX_SCALE, group, q90, records, write_csv
from geodesy import Geodesic, angle

# Design fixed before running this sweep. The 0.05 screen was proposed after V1 review.
RATIOS = (.01, .03, .05, .10, .12, .30, .80, 1.20, 2.)
# lat/lon, baseline bearing and length. No coordinates repeat the review inputs.
BASELINES = [
    ("submetre", (-33.1, 18.4), 33., .2),
    ("dateline", (51., 179.99999), 103., 10.),
    ("arctic", (78., -44.), 271., 1000.),
]


def evaluate(earth, label, source, start, center, radii, n):
    separation=earth.inverse((-start[0],center[1]),center).s
    separation=math.copysign(separation,start[0]+center[0])
    cells,raw=[],[]
    for radius in radii:
        trial=records(earth,label,start,center,radius,n)
        stats=group(trial,separation)
        plane_errors=[]
        for row in trial:
            # Exact two-vector addition in the Euclidean terminal tangent frame.
            relative=math.radians(row["direction_deg"]-row["base_azi2_deg"])
            along=row["base_s_m"]+radius*math.cos(relative)
            across=radius*math.sin(relative)
            delta=err=None
            if row["change_deg"] is not None and math.hypot(along,across)>1e-13:
                delta=math.degrees(math.atan2(across,along))
                err=abs(angle(delta-row["change_deg"]))
                plane_errors.append(err)
            fields=("case","radius_m","direction_deg","end_lat","end_lon","moved_azi1_deg",
                    "change_deg","linear_deg","lin_error_deg","relation","origin_transit")
            raw.append(dict(**{key:row[key] for key in fields},plane_deg=delta,plane_error_deg=err))
        amp=stats["same_q90_change_deg"]
        pq=q90(plane_errors)
        stats.update(source=source,start_lat=start[0],start_lon=start[1],center_lat=center[0],
                     center_lon=center[1],phase_deg=0,plane_q90_error_deg=pq,
                     plane_ratio=pq/amp if amp and pq is not None else None)
        cells.append(stats)
    return cells,raw


def draw(cells,folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4.8),layout="constrained")
    fig.patch.set_facecolor("#faf9f5")
    fig.suptitle("Bearing uncertainty on short geodesics",fontsize=19,weight="bold")
    colors=["#176f80","#ad4f30","#5b6885"]
    marks=["o","s","^"]
    for (label,_,_,length),color,marker in zip(BASELINES,colors,marks):
        line=[c for c in cells if c["case"]==label]
        x=[c["radius_over_m12"] for c in line]
        for ax,field in zip(axes,["same_error_ratio","plane_ratio"]):
            ax.plot(x,[c[field] for c in line],color=color,lw=1,alpha=.78)
            ax.scatter(x,[c[field] for c in line],facecolors="none",edgecolors=color,
                       marker=marker,s=40,label=f"{length:g} m baseline")
    for ax,title in zip(axes,["Reduced-length first order","Finite tangent-plane displacement"]):
        ax.set_title(title,loc="left",size=11,weight="bold")
        ax.set(xscale="log",yscale="log",xlabel="Displacement radius / |reduced length|")
        ax.grid(True,which="major",color="#d3d8d4",lw=.7)
        ax.set_facecolor("#faf9f5")
        ax.axvline(POSTHOC_MAX_SCALE,c="#576767",ls=":",lw=1)
        ax.spines[["top","right"]].set_visible(False)
    axes[0].axhline(.05,c="#414d50",ls="--",lw=1,label="5% residual limit")
    axes[0].set_ylabel("P90 absolute residual / P90 observed change")
    axes[0].legend(fontsize=8,frameon=False)
    fig.savefig(folder/"short-baselines.png",dpi=160)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--figure",action="store_true")
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    earth=Geodesic()
    cells,raw=[],[]
    reviews=[
        ("review-40",(40,0),(40,.000001),(.01,.1,1),64),
        ("review-45",(45,0),(45,.00005),(1,10),64),
        ("through-start",(10,0),(10.00001,0),(2,),32),
        ("nanometres",(45,0),(45,.00000000000005),(1,),4),
        ("coincident",(10,0),(10,0),(1,),32),
        ("double",(10,0),(-10,179.99),(1,),32),
    ]
    for label,a,b,radii,n in reviews:
        c,r=evaluate(earth,label,"review-and-controls",a,b,radii,n)
        cells.extend(c)
        raw.extend(r)
    for label,a,heading,s in BASELINES:
        b=earth.direct(a,heading,s)[0]
        m=earth.inverse(a,b).m
        c,r=evaluate(earth,label,"new-scale-grid",a,b,[ratio*abs(m) for ratio in RATIOS],64)
        cells.extend(c)
        raw.extend(r)
    write_csv(args.out/"scale-cells.csv",cells)
    write_csv(args.out/"scale-directions.csv",raw)
    swept=[c for c in cells if c["source"]=="new-scale-grid"]
    short=[c for c in swept if c["posthoc_scale_eligible"]]
    failures=[c for c in swept if c["h1_status"]=="fail"]
    review=[c for c in cells if c["source"]=="review-and-controls"]
    assert len(short)==9 and all(c["posthoc_pass"] for c in short)
    assert sum(c["h1_status"]=="fail" for c in review)==6
    assert next(c for c in review if c["case"]=="nanometres")["h1_status"]=="unestimable"
    assert next(c for c in review if c["case"]=="through-start")["origin_transits"]==1
    assert all(c["flips"]==0 for c in swept+review)
    print(f"新增网格 {len(swept)} 格，原 H1 未通过 {len(failures)}，"
          f"后验尺度筛选通过 {len(short)}/{len(short)}，筛内最差比值 "
          f"{max(c['same_error_ratio'] for c in short):.8g}。")
    print(f"新增网格平面有限位移模型的最差比值 {max(c['plane_ratio'] for c in swept):.8g}。")
    print(f"评审案例和两个多解对照 {len(review)} 格；全部实测共 {len(raw)} 条。")
    if args.figure:
        draw(cells,args.out)

if __name__=="__main__":
    main()
