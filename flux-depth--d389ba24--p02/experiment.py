"""Run the registered study. The resulting CSV files contain every case, paired by seed."""
import argparse
import csv
import json
from pathlib import Path
from collections import defaultdict
import numpy as np
from physics import DT, N, DEPTHS, Inversion, observation_matrix, simulate

KINDS = ("smooth", "plateau", "pulse")
SIGMAS = (.01, .05)
METHODS = ("ls", "tsvd", "ridge")


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    trials, observations, traces = [], [], []
    cells = defaultdict(list)
    inverses = {d: Inversion(observation_matrix(d)) for d in DEPTHS}
    for shape in KINDS:
        truth, temps = simulate(shape)
        for d, clean in zip(DEPTHS, temps):
            inv = inverses[d]
            for sigma in SIGMAS:
                for seed in range(12):
                    y = clean + sigma * np.random.default_rng(seed).standard_normal(N)
                    fits = inv.solve(y, sigma)
                    for name, est in fits.items():
                        err = np.linalg.norm(est.flux-truth) / np.linalg.norm(truth)
                        cells[(shape, d, sigma, name)].append(err)
                        trials.append(dict(shape=shape, depth_m=d, sigma_K=sigma,
                            seed=seed, method=name, relative_l2=err,
                            residual_K=np.linalg.norm(inv.a @ est.flux-y),
                            parameter=est.tuning))
                    if seed == 0:
                        for i in range(N):
                            traces.append(dict(shape=shape, depth_m=d, sigma_K=sigma,
                                seed=seed, end_s=(i+1)*DT, observed_K=y[i], clean_K=clean[i],
                                truth_Wm2=truth[i], **{n+"_Wm2":e.flux[i] for n,e in fits.items()}))
            for i in range(N):
                observations.append(dict(shape=shape, depth_m=d, end_s=(i+1)*DT,
                                         clean_K=clean[i], truth_Wm2=truth[i]))
    summary = [dict(shape=k[0],depth_m=k[1],sigma_K=k[2],method=k[3],
                    median=np.median(v),p90=np.quantile(v,.9),seeds=len(v))
               for k,v in cells.items()]
    wins = sum(np.median(v)<np.median(cells[k[:-1]+("ls",)]) for k,v in cells.items() if k[3]=="ridge")
    edge = np.median(cells[("pulse", DEPTHS[-1], SIGMAS[-1], "ridge")])
    result = dict(H1_wins=int(wins),H1_cells=18,H1_supported=bool(wins>=12),
                  H2_deep_pulse_median=edge,H2_supported=bool(edge>.35))
    for filename, rows in (("trials",trials),("summary",summary),("observations",observations),("traces",traces)):
        write_rows(out/(filename+".csv"),rows)
    (out/"findings.json").write_text(json.dumps(result,indent=2)+"\n")
    return result


def figure(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    with (out/"traces.csv").open() as f:
        records=list(csv.DictReader(f))
    fig, axes=plt.subplots(2,3,sharex=True,sharey=True,figsize=(11,5.3),constrained_layout=True)
    for ax,(shape,d) in zip(axes.flat, ((s,d) for d in (DEPTHS[0],DEPTHS[-1]) for s in KINDS)):
        subset=[r for r in records if r["shape"]==shape and float(r["depth_m"])==d and float(r["sigma_K"])==.05]
        t=[float(r["end_s"])-DT/2 for r in subset]
        for key,color in (("truth","#222222"),("tsvd","#bd6829"),("ridge","#006d77")):
            ax.plot(t,[float(r[key+"_Wm2"])/1000 for r in subset],label=key,linewidth=1.7,
                    color=color,drawstyle="steps-mid")
        ax.axhline(0,color="#aaaaaa",linewidth=.6)
        ax.set_title(f"{shape}   |   {d*1000:g} mm")
        ax.grid(alpha=.18)
    axes[0,0].legend(fontsize=8)
    fig.supxlabel("Time (s), half-second bins")
    fig.supylabel("Boundary heat flux (kW/m²)")
    fig.suptitle("What survives diffusion?    Sensor noise 0.05 K, seed 0")
    fig.savefig(out/"recovery.png",dpi=130)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(study(args.out),indent=2))
    figure(args.out)
