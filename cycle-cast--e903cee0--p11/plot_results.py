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


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("backtest_dir",type=Path)
    p.add_argument("target",type=Path)
    a = p.parse_args()
    chart(a.backtest_dir,a.target)
