"""Command-line experiments. Outputs are deterministic for fixed seed and versions."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path

import numpy as np
from .moments import check
from .model import Case
from .propagate import simulate, independent_check

DEFAULT = {"looks":[8192,32768,131072],"endpoint_relative_width":.025,"seed":29761,"reference_n":524288}

def save(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8")

def table(path,rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def run_case(raw,settings,index,cells):
    c = Case.parse(raw)
    looks = settings["looks"]
    if not isinstance(looks,list) or not looks or any(type(n)!=int or n<100 for n in looks) or sorted(set(looks))!=looks:
        raise ValueError("looks must be strictly increasing integers >=100")
    n, tol, seed = (settings[k] for k in ("reference_n","endpoint_relative_width","seed"))
    if type(n)!=int or n<100 or not 0<tol<=1 or type(seed)!=int or seed<0:
        raise ValueError("require integer reference_n >=100, nonnegative seed, tolerance in (0,1]")
    streams = np.random.SeedSequence([seed,index]).spawn(2)
    r,x = simulate(c,streams[0],looks,tol)
    ref = independent_check(c,streams[1],n,r["intervals_ohm"],.05/(3*cells),r["variance_exists"])
    r.update(input=raw,settings=settings,stream_index=index,reference=ref,gum_model_calls=1,
             mass_definition="conditional on Vin > Vout",reference_band_alpha=.05/(3*cells))
    if r["domain"]=="bounded":
        r["quadrature_moments"]=[check(c,order) for order in (16,32)]
    r["endpoint_errors_ohm"]={k:(np.array(v)-ref["quantiles_ohm"]).tolist() for k,v in r["intervals_ohm"].items()}
    return r,x

def axes(p,name):
    vals = p[name]
    if not isinstance(vals,list) or not vals or len(set(vals))!=len(vals) or not all(type(v) in (float,int) and math.isfinite(v) for v in vals):
        raise ValueError(name+" must contain distinct finite numbers")
    return vals

def draw_map(path,rows,margins,scales,fractions):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,ax = plt.subplots(1,len(fractions),figsize=(3.8*len(fractions)+1.4,4.2),squeeze=False,layout="constrained")
    maxerr=max(.01,max(abs(r["gum_mass"]-.95) for r in rows))
    for panel,f in zip(ax[0],fractions):
        data=np.zeros((len(margins),len(scales)))
        for row in rows:
            if row["shared_fraction"]!=f:
                continue
            i,j=margins.index(row["margin_V"]),scales.index(row["halfwidth_V"])
            err=row["gum_mass"]-.95
            data[i,j]=err
            text=f"{100*err:+.1f}"+(" ×" if row["domain"]!="bounded" else "")
            panel.text(j,i,text,ha="center",va="center",color="white" if abs(err)>.62*maxerr else "#111111")
        im=panel.imshow(data,cmap="RdBu",vmin=-maxerr,vmax=maxerr,aspect="auto")
        panel.set(xticks=range(len(scales)),xticklabels=scales,yticks=range(len(margins)),yticklabels=margins,
                  xlabel="Voltage noise scale (V)",title=f"Shared variance fraction {f:g}")
    ax[0,0].set_ylabel("Nominal denominator margin (V)")
    fig.suptitle("Full-covariance GUM interval mass error\nPercentage points from 95%   ·   × pole in support",fontsize=13)
    fig.colorbar(im,ax=ax.ravel().tolist(),label="Mass − 0.95",shrink=.75)
    fig.savefig(path,dpi=145)
    plt.close(fig)

def study(p,out):
    margins,scales,fractions=(axes(p,k) for k in ("margins_V","halfwidths_V","shared_fractions"))
    if min(scales)<=0 or min(fractions)<0 or max(fractions)>1:
        raise ValueError("positive scales and shared fractions in [0,1] required")
    settings={k:p[k] for k in DEFAULT}
    cells=list(itertools.product(margins,scales,fractions))
    rows,details=[],[]
    for i,(m,s,f) in enumerate(cells):
        independent=s*math.sqrt(1-f)
        widths=dict(rref=1,shared=s*math.sqrt(f),vin=independent,vout=independent)
        raw=dict(rref=1000,vin=1,vout=1-m,errors={k:{"halfwidth":v} for k,v in widths.items()})
        r,_=run_case(raw,settings,i,len(cells))
        details.append(r)
        ref=r["reference"]
        row=dict(cell=i,margin_V=m,halfwidth_V=s,shared_fraction=f,domain=r["domain"],invalid_mass=ref["invalid_probability"],
                 mc_calls=r["mc_calls"],stop=r["stopped_by"],ref_calls=ref["calls"],gum_calls=1,
                 gum_u_relative_error=None if not ref["sd_ohm"] else r["gum_u_ohm"]/ref["sd_ohm"]-1)
        for method,v in ref["methods"].items():
            row.update({method+"_mass":v["mass"],method+"_lo":v["band"][0],method+"_hi":v["band"][1]})
        rows.append(row)
    witness=[r["cell"] for r in rows if r["domain"]=="bounded" and r["margin_V"]<=4*r["halfwidth_V"]
             and (r["gum_hi"]<.93 or r["gum_lo"]>.97) and r["mc_lo"]>=.94 and r["mc_hi"]<=.96]
    h2=[r for r in rows if r["margin_V"]==.5 and r["halfwidth_V"]==.005 and r["shared_fraction"] in (0,.8)]
    summary=dict(h1_witnesses=witness,h1_supported=bool(witness),h2_cells=[r["cell"] for r in h2],
                 h2_supported=all(abs(r["gum_u_relative_error"])<=.02 for r in h2) if len(h2)==2 else None,
                 cells=len(rows),capped=sum(r["stop"]=="cap" for r in rows))
    save(out/"summary.json",summary)
    save(out/"cells.json",details)
    table(out/"map.csv",rows)
    draw_map(out/"map.png",rows,margins,scales,fractions)
    return summary

def main():
    parser=argparse.ArgumentParser(description="Propagate bounded correlated voltage errors through a divider.")
    parser.add_argument("command",choices=("case","study","calibration"))
    parser.add_argument("config",type=Path)
    parser.add_argument("--out",required=True,type=Path)
    a=parser.parse_args()
    try:
        config=json.loads(a.config.read_text())
        a.out.mkdir(parents=True,exist_ok=True)
        if a.command=="study":
            result=study(config,a.out)
        else:
            if a.command=="calibration":
                from .calibration import evaluate
                r,x=evaluate(config)
                save(a.out/"input.json",config)
            else:
                r,x=run_case(config,DEFAULT,0,1)
            save(a.out/"case.json",r)
            ps=np.linspace(0,1,201)
            table(a.out/"distribution.csv",[dict(probability=p,resistance_ohm=v) for p,v in zip(ps,np.quantile(x,ps))])
            result={k:r[k] for k in ("domain","intervals_ohm","invalid_probability","mc_calls","stopped_by") if k in r}
        print(json.dumps(result,indent=2))
    except (KeyError,TypeError,ValueError,OSError) as exc:
        parser.exit(2,f"bridge_ratio: {exc}\n")

if __name__=="__main__":
    main()
