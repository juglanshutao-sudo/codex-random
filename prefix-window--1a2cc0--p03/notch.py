"""Replay the independent V1 review cases and map the equalizer-mask transition."""
import argparse
import json
from pathlib import Path

import numpy as np

from receiver import Transmission, qpsk
from study import save_table


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    records = []
    gains = (.99, 1-1e-8, 1-3e-9, 1-1.9e-9, 1-1e-9, 1)
    for gain in gains:
        for seed in (7,19):
            tx = Transmission(qpsk(32,seed),8,((0,1),(4,gain)))
            for offset in (-5,-4,-3,0):
                for cfo in (-.25,0,.05,.25):
                    observation = tx.observe(offset,cfo)
                    records.append(dict(echo=gain, seed=seed, n=32, cp=8)
                                   | tx.conditioning() | observation.metrics)
    save_table(folder/"notches.csv",records)
    per_point = {}
    for r in records:
        key = (r["echo"],r["seed"],r["offset"])
        per_point.setdefault(key,[]).append(r["boundary_residual"])
    inside = [r for r in records if r["safe_nominal"] and r["cfo"]==0]
    summary = {"cases":len(records), "maximum_cfo_span_of_boundary_residual":
               max(float(np.ptp(v)) for v in per_point.values()),
               "safe_zero_cfo_max_boundary_residual":max(r["boundary_residual"] for r in inside),
               "safe_zero_cfo_max_timing_evm":max(r["evm_timing"] for r in inside)}
    (folder/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    plot(folder/"notch-transition.png",records,gains)
    return summary


def plot(path,records,gains):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes=plt.subplots(1,2,figsize=(10.8,4.8),sharey=True)
    fig.subplots_adjust(top=.78,bottom=.25,left=.09,right=.97,wspace=.15)
    fig.suptitle("When four carriers cross the equalizer threshold",x=.09,y=.955,ha="left",
                 fontsize=19,weight="bold")
    labels=["10⁻²","10⁻⁸","3×10⁻⁹","1.9×10⁻⁹","10⁻⁹","0"]
    for ax,offset in zip(axes,(-4,-5)):
        rows=[next(r for r in records if r["seed"]==7 and r["offset"]==offset
                   and r["cfo"]==0 and r["echo"]==g) for g in gains]
        ax.axvspan(2.5,5.5,color="#ecece5")
        for key,marker,color,label in (("boundary_residual","o","#007179","All-bin boundary residual"),
                                       ("evm_timing","x","#a74226","Retained-bin ZF EVM")):
            ax.scatter(range(6),[r[key] for r in rows],marker=marker,c=color,label=label,zorder=3)
        ax.set(yscale="log",xticks=range(6),xticklabels=labels,xlim=(-.5,5.5),ylim=(1e-17,1e9),
               title=f"{'Safe endpoint' if offset==-4 else 'One sample early'}   δ = {offset}")
        ax.grid(axis="y",alpha=.3)
        ax.spines[["right","top"]].set_visible(False)
        ax.tick_params(axis="x",labelsize=8)
    axes[0].set_ylabel("Normalized RMS error")
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",bbox_to_anchor=(.50,.004),ncol=2,frameon=False)
    fig.text(.5,.13,"Notch depth |1 − echo gain| (six discrete conditions)",ha="center")
    fig.text(.09,.84,"N = 32    /    CP = 8    /    seed 7    /    zero CFO    /    shaded: 28 of 32 carriers retained",fontsize=10)
    fig.savefig(path,dpi=145)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    print(json.dumps(main(parser.parse_args().out),indent=2))
