"""Draw fold error and the highest-error model origin from backtest outputs."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as dates
import matplotlib.pyplot as plt

MODEL = "#166f71"
WEEK = "#b86435"

def chart(backtest_dir, target):
    summary = json.loads((backtest_dir/"summary.json").read_text())
    with (backtest_dir/"predictions.csv").open() as f:
        rows = list(csv.DictReader(f))
    folds = {t:s for t,s in summary["by_origin"].items() if s["n"]}
    largest = max(folds, key=lambda t:folds[t]["forecast"]["mae"])
    selected = [r for r in rows if r["origin"]==largest]
    fig, (a,b) = plt.subplots(2,1,figsize=(9.2,6.2),layout="constrained")
    for ax in (a,b):
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.16)
        ax.set_axisbelow(True)
    xs = [datetime.fromisoformat(t) for t in folds]
    for x,s in zip(xs,folds.values()):
        a.plot([x,x],[s["weekly"]["mae"],s["forecast"]["mae"]],c="#aaa",lw=1.7)
    for method,color,label,marker in (("weekly",WEEK,"Last week","s"),("forecast",MODEL,"Ridge","o")):
        a.scatter(xs,[s[method]["mae"] for s in folds.values()],c=color,label=label,marker=marker,zorder=3)
    a.xaxis.set_major_locator(dates.MonthLocator(interval=2))
    a.xaxis.set_major_formatter(dates.DateFormatter("%b %Y"))
    a.set_ylabel("MAE (rentals/hour)")
    a.set_title("Paired error at each forecast origin",loc="left",weight="bold")
    a.legend(frameon=False,loc="upper left",ncols=2)
    leads = [int(r["lead"]) for r in selected]
    for method,color,label,ls in (("forecast",MODEL,"Ridge","-"),("weekly",WEEK,"Last week","--")):
        b.plot(leads,[float(r[method]) for r in selected],color=color,label=label,ls=ls,lw=2)
    b.plot(leads,[float(r["actual"]) if r["actual"] else float("nan") for r in selected],
           color="#232a38",label="Observed",marker=".",lw=2.1)
    for r in selected:
        if r["actual"]=="":
            k=int(r["lead"])
            b.axvspan(k-.5,k+.5,color="#e6e9e8",zorder=-1)
    b.set(xlabel="Hours after issue (shading marks missing observations)",ylabel="Rentals/hour")
    b.set_title(f"Largest ridge MAE  ·  issued {largest.replace('T',' ')}",loc="left",weight="bold")
    b.legend(frameon=False,ncols=3,loc="upper left")
    fig.savefig(target,dpi=150)
    plt.close(fig)


def band_chart(results, target):
    report = json.loads((results/"coverage.json").read_text())
    leads = sorted(map(int,report["by_lead"]))
    cells = [report["by_lead"][str(k)] for k in leads]
    coverage = [100*r["coverage"] if r["coverage"] is not None else float("nan") for r in cells]
    width = [r["mean_width"] for r in cells]
    fig,(a,b) = plt.subplots(2,1,figsize=(8.5,5.3),sharex=True,layout="constrained")
    for ax in (a,b):
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.17)
        ax.set_axisbelow(True)
    a.plot(leads,coverage,color=MODEL,marker="o",ms=4,lw=1.6,label="Observed coverage")
    a.axhline(100*report["nominal_coverage"],ls="--",c=WEEK,label="Nominal coverage")
    a.set_ylabel("Covered (%)")
    a.set_ylim(0,102)
    a.set_title("How often did each hourly band cover actual rentals?",loc="left",weight="bold")
    a.legend(frameon=False,loc="lower right",ncols=2)
    b.bar(leads,[x if x is not None else float("nan") for x in width],color=MODEL,width=.72)
    b.set(ylabel="Mean width (rentals/hour)",xlabel="Hours after the forecast was issued")
    b.set_title("Width of the band at each lead",loc="left",weight="bold")
    b.set_xticks(leads if len(leads)<=24 else leads[::max(1,len(leads)//12)])
    fig.savefig(target,dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("backtest_dir",type=Path)
    p.add_argument("target",type=Path)
    p.add_argument("--bands", action="store_true", help="plot results from the bands command")
    a = p.parse_args()
    if a.bands:
        band_chart(a.backtest_dir,a.target)
    else:
        chart(a.backtest_dir,a.target)
