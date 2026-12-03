"""Rebuild the evidence directory from the bundled source values."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median

from sensitivity import plot as plot_scale, regroup, sensitivity_rows
from falling_ball import ROOT, dfaxen, faxen, haberman_sayre, literature, load_measurement


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")


def build_plot(rows, dest):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FuncFormatter

    ink, teal, red, ochre = "#203138", "#00786f", "#a34928", "#737065"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#acb1ad",
                         "text.color": ink, "axes.labelcolor": ink, "xtick.color": ink, "ytick.color": ink,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.2, 5.7), dpi=150)
    fig.subplots_adjust(left=.075, right=.98, top=.75, bottom=.25, wspace=.26)
    fig.text(.075,.916,"How much drag can a tube add?",fontsize=22,weight="bold")
    fig.text(.075,.85,"Independent Brookfield reference  /  12 sphere–tube geometries  /  Phetmatsri et al. (2013)",fontsize=10)
    x = [p["lambda"] for p in rows]
    domain = [i/1000 for i in range(0, 921)]
    a.axhline(1,color=ochre,ls=":",lw=1.4,label="Stokes")
    a.plot(domain,[faxen(z) for z in domain],color=teal,lw=2,label="Faxén (5th order)")
    a.plot(domain,[haberman_sayre(z) for z in domain],color=red,ls="--",lw=1.6,label="Haberman–Sayre")
    y=[p["speed_observed"] for p in rows]
    a.errorbar(x,y,xerr=[p["U_lambda"] for p in rows],
               yerr=[[v-p["speed_observed_lo"] for v,p in zip(y,rows)],
                     [p["speed_observed_hi"]-v for v,p in zip(y,rows)]],
               fmt="o",ms=4.4,color=ink,ecolor="#727d82",elinewidth=1,capsize=2,label="Measured 1/k")
    a.set_title("A    Speed in tube / unbounded speed",loc="left",fontsize=11,weight="bold",pad=12)
    b.set_title("B    Estimated / reference viscosity",loc="left",fontsize=11,weight="bold",pad=12)
    b.axhline(1,color=ink,lw=1.0)
    b.axhline(2,color="#afb6b1",lw=.9,ls="--")
    for name,c,m,label in [("stokes",ochre,"s","Stokes"),("faxen",teal,"o","Faxén (5th order)"),("hs",red,"^","Haberman–Sayre")]:
        b.scatter(x,[p[name+"_ratio"] for p in rows],color=c,s=25,marker=m,label=label,
                  edgecolor="white",linewidth=.4,zorder=3)
    b.annotate("twice the reference",(.03,2),xytext=(0,4),textcoords="offset points",fontsize=8,color="#5c665f")
    for ax,lows,highs,ticks in [(a,.004,1.4,[.005,.01,.03,.1,.3,1]),(b,.38,220,[.5,1,2,5,10,30,100])]:
        ax.set(xlim=(-.005,.965),ylim=(lows,highs),yscale="log",xlabel="Diameter ratio  λ = d/D")
        ax.yaxis.set_major_locator(FixedLocator(ticks))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.tick_params(which="both",direction="out",length=3)
        ax.grid(axis="y",which="major",color="#dee2df",lw=.7)
        ax.legend(frameon=False,fontsize=8.5,loc="best")
    fig.text(.075,.112,"A   Bars show the reported 95% expanded uncertainties in λ and k, with the k limits inverted.",fontsize=9)
    fig.text(.075,.067,"B   Unity marks agreement. All five geometries at λ ≥ 0.80 exceed twice the reference after the fifth-order correction.",fontsize=9)
    fig.savefig(dest,facecolor="white",metadata={"Software":"Matplotlib"})
    plt.close(fig)


def main(dest):
    dest.mkdir(parents=True,exist_ok=True)
    rows = literature()
    for p in rows:
        r=p["lambda"]
        f=p["F_faxen5"]
        p["D_elasticity"]=-r*dfaxen(r)/f
        p["D_minus_1pct_mu_change_pct"]=100*(faxen(r/.99)/f-1)
        p["D_plus_1pct_mu_change_pct"]=100*(faxen(r/1.01)/f-1)
    with (dest/"geometry_results.csv").open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    stats={}
    for name in ("small","middle","strong","all"):
        sub=[p for p in rows if name=="all" or p["group"]==name]
        stats[name]={"n":len(sub),
                     "median_absolute_error_pct":{m:median(abs(p[m+"_error_pct"]) for p in sub) for m in ("stokes","faxen","hs")},
                     "inside_vertical_interval":{m:sum(p[m+"_in_k_interval"] for p in sub) for m in ("stokes","faxen","hs")},
                     "faxen_box_contains_one":sum(p["faxen_box_contains_one"] for p in sub),
                     "faxen_abs_error_over_100pct":sum(abs(p["faxen_error_pct"])>100 for p in sub)}
    write_json(dest/"summary.json",stats)
    for key in ("ma_glycerol","lab_interval","shared_ruler"):
        write_json(dest/(key+".json"),load_measurement(ROOT/"examples"/(key+".json")))
    build_plot(rows,dest/"wall_effect.png")
    sensitivity = sensitivity_rows(rows)
    with (dest/"scale_and_rounding.csv").open("w",newline="",encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=sensitivity[0].keys())
        writer.writeheader()
        writer.writerows(sensitivity)
    write_json(dest/"regrouped.json", regroup(sensitivity))
    plot_scale(sensitivity, dest/"shared_scale.png")
    print(f"{len(rows)} geometries; low-ratio median |error| (%) = {stats['small']['median_absolute_error_pct']}")
    print(f"Strong confinement: {stats['strong']['faxen_abs_error_over_100pct']}/{stats['strong']['n']} above 100% error")


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=ROOT/"evidence")
    main(cli.parse_args().out)
