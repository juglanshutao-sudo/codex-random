"""Write the recovery table, simulation diagnostics and publication figure."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

from shockband import BASE_PHASES, DAYS


def read(path):
    with path.open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))


def persistent_entry(values, start=0, tol=.01):
    bad = np.flatnonzero(np.abs(np.asarray(values[start:]) - .9) > tol + 1e-12)
    entry = start if not bad.size else start + bad[-1] + 1
    return int(entry) if entry < len(values) else None


def render(folder, out):
    rows = read(folder / "expected.csv")
    exact = {(r["scenario"],int(r["day"]),r["method"]):r for r in rows}
    sample = {(r["scenario"],int(r["day"]),r["method"]):float(r["mean"])
              for r in read(folder / "daily.csv") if r["metric"] == "coverage"}
    def series(s,m,metric):
        return np.array([float(exact[s,t,m][metric]) for t in range(DAYS)])
    out.mkdir(parents=True,exist_ok=True)
    phases = {k:np.arange(v[0],v[1]) for k,v in BASE_PHASES.items()}
    phases.update(weekdays=np.flatnonzero(np.arange(DAYS)%7<5),
                  weekends=np.flatnonzero(np.arange(DAYS)%7>=5))
    diagnostics=[]
    for r in read(folder/"summary.csv"):
        s, phase, m, metric = [r[c] for c in ("scenario","phase","method","metric")]
        analytic=np.mean(series(s,m,metric)[phases[phase]])
        mean,se=float(r["mean"]),float(r["se"])
        diff=mean-analytic
        # Zero observed path variation can arise for rare misses as well as known widths.
        z=diff/se if se>1e-10 else None
        if m == "oracle" and metric == "width" and abs(diff)>1e-9:
            raise ValueError(f"Deterministic metric differs: {(s,phase,m,metric)}")
        diagnostics.append((s,phase,m,metric,analytic,mean,se,diff,z))
    with (out/"diagnostics.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(("scenario","phase","method","metric","analytic","simulation","se","difference","z"))
        writer.writerows(diagnostics)

    colors={"rolling19":"#007d68","rolling49":"#184374","rolling199":"#a15014","fixed49":"#8a8c94"}
    figure, axes=plt.subplots(1,3,figsize=(13.5,4.9),layout="constrained")
    line_styles={"rolling19":"-","rolling49":"-","rolling199":"-","fixed49":":"}
    for ax,(s,title,end) in zip(axes,[("rise","Persistent rise · 1 → 3",209),
                                       ("fall","Persistent fall · 3 → 1",209),
                                       ("pulse","Seven-day pulse · 1 → 3 → 1",74)]):
        ax.axhspan(.89,.91,color="#e2e9e4",alpha=.9)
        if s=="pulse":
            ax.axvspan(0,6.95,color="#f6e2cc",alpha=.65)
        for m in ["rolling19","rolling49","rolling199","fixed49"]:
            ax.plot(np.arange(end+1), series(s,m,"coverage")[:end+1], line_styles[m],
                    color=colors[m],lw=2.4 if m=="rolling49" else 1.7,label=m)
        marks=([0,7,24,48,80,125,180] if s!="pulse" else [0,6,7,16,32,48,69])
        ax.scatter(marks,[sample[s,t,"rolling49"] for t in marks],s=23,color="white",
                   edgecolor=colors["rolling49"],zorder=4,label="rolling49 simulation")
        ax.set_xlim(-2,end)
        ax.set_ylim(.36,1.025)
        ax.set_title(title,loc="left",fontsize=12,fontweight="bold")
        ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
        ax.set_xlabel("Days since initial change")
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#d1d1d1",linewidth=.6)
        ax.spines[["top","right"]].set_visible(False)
    axes[0].set_ylabel("Marginal coverage")
    handles,labels=axes[0].get_legend_handles_labels()
    figure.legend(handles,["Rolling 19","Rolling 49","Rolling 199","Fixed 49","Simulated rolling 49"],
                  loc="outside lower center",ncols=5,frameon=False)
    figure.suptitle("A rolling interval recovers on the scale of its history",
                    x=.01,ha="left",fontsize=17,fontweight="bold")
    figure.savefig(out/"recovery.png",dpi=145)
    plt.close(figure)

    with (out/"durations.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(("scenario","method","starting_day","coverage_at_start","first_sustained_89_to_91"))
        for s,start in [("rise",0),("fall",0),("pulse",7)]:
            for m in ["rolling19","rolling49","rolling199","fixed49","fixed199","oracle"]:
                c=series(s,m,"coverage")
                writer.writerow((s,m,start,c[start],persistent_entry(c,start)))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("results",type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    render(args.results,args.output)
