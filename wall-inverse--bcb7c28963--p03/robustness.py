"""Calibration stress tests and a sensitivity map over the registered parameter box."""
import argparse
import csv
from pathlib import Path

import numpy as np

from thermal import CUTOFF, LENGTH, SAMPLES, SIGMA, Grid, log_amplitude, write_csv

SCENARIOS = {"calibrated": (1.,1.), "common_120": (1.2,1.2),
             "six_only_110": (1.,1.1), "six_only_120": (1.,1.2)}


def log_gradient(k, c, hours):
    """Analytic derivatives d log|q| / d (log k, log C)."""
    z = LENGTH*np.sqrt(2j*np.pi*c*1e6/(k*hours*3600))
    derivative_c = .5*(1-z/np.tanh(z)).real
    return np.stack([1-derivative_c, derivative_c], axis=-1)


def profile_gain(residual, sigma, calibration=None, calibration_sigma=None):
    """Eliminate a shared log gain by weighted least squares along axis zero."""
    n = residual.shape[0]
    numerator = residual.sum(axis=0)/sigma**2
    precision = n/sigma**2
    if calibration is not None:
        precision += 1/calibration_sigma**2
        numerator += calibration/calibration_sigma**2
    gain = numerator/precision
    chi2 = np.sum(((residual-gain)/sigma)**2, axis=0)
    if calibration is not None:
        chi2 += ((gain-calibration)/calibration_sigma)**2
    return gain, chi2


def sensitivity(out, grid):
    k, c = grid.k[:,None],grid.c[None,:]
    # Four repetitions per frequency: whitened unique rows multiplied by sqrt(4).
    rows = np.stack([log_gradient(k,c,h) for h in (24,6)],axis=-2) * (2/SIGMA)
    singular = np.linalg.svd(rows,compute_uv=False)
    small = singular[...,1]
    np.savez_compressed(out/"sensitivity_box.npz",k=grid.k,c=grid.c,s_min=small,
                        s_max=singular[...,0])
    records = []
    for label,flat in (("minimum", small.argmin()), ("maximum", small.argmax())):
        i,j=np.unravel_index(flat,small.shape)
        records.append(dict(extreme=label,k=grid.k[i],c=grid.c[j],s_min=small[i,j],
                            grid_size=len(grid.k),evaluated=small.size))
    write_csv(out/"box_extrema.csv",records)
    return small


def scale_demo(out):
    records = []
    for sample,(k,c) in SAMPLES.items():
        for scale in (.7,.85,1.,1.2,1.5):
            for h in (3,6,12,18,24,36,48):
                base = log_amplitude(k,c,h)
                equivalent = log_amplitude(k*scale,c*scale,h)-np.log(scale)
                records.append(dict(sample=sample,k=k*scale,c=c*scale,sensor_gain=1/scale,
                                    period_h=h,expected_flux=np.exp(base),
                                    alternative_flux=np.exp(equivalent),log_difference=equivalent-base))
    write_csv(out/"scale_symmetry.csv",records)
    return max(abs(r["log_difference"]) for r in records)


def stress(out, grid):
    with (out/"observations.csv").open() as f:
        baseline = {}
        for r in csv.DictReader(f):
            if r["design"] == "wide":
                baseline.setdefault((r["sample"],int(r["replicate"])),[]).append(r)
    outcomes, observed, fields = [], [], {}
    p = np.array([24]*4+[6]*4)
    modeled = np.stack([grid.logflux(h) for h in p])
    for (sample,rep), rows in baseline.items():
        assert [int(r["period_h"]) for r in rows] == p.tolist()
        truth = SAMPLES[sample]
        model_truth = log_amplitude(*truth,p)
        future_truth = log_amplitude(*truth,3)
        reference_z = np.random.default_rng(np.random.SeedSequence(
            [85113,list(SAMPLES).index(sample),rep])).normal()
        reference = np.log(1.2) + .025*reference_z
        for scenario,(gain_long,gain_short) in SCENARIOS.items():
            gains = np.where(p==24,gain_long,gain_short)
            y = np.array([float(r["log_flux"]) for r in rows])+np.log(gains)
            for index,r in enumerate(rows):
                observed.append(dict(sample=sample,replicate=rep,scenario=scenario,
                                     reading=index+1,period_h=p[index],applied_gain=gains[index],
                                     observed_flux=np.exp(y[index])))
            residual = y[:,None,None]-modeled
            strategies = ["fixed"]
            if scenario=="common_120":
                strategies.extend(["free","reference"])
            for strategy in strategies:
                if strategy=="fixed":
                    score = np.sum((residual/SIGMA)**2,axis=0)
                    true_score = np.sum(((y-model_truth)/SIGMA)**2)
                    best_gain = 0.
                else:
                    ref_args = dict(calibration=reference,calibration_sigma=.025) if strategy=="reference" else {}
                    gain,score = profile_gain(residual,SIGMA,**ref_args)
                    _,true_score = profile_gain(y-model_truth,SIGMA,**ref_args)
                    best_gain = gain.flat[score.argmin()]
                delta = score-score.min()
                compatible = delta<=CUTOFF
                lo,hi = (np.min(grid.logflux(3)[compatible]),np.max(grid.logflux(3)[compatible]))
                i,j = np.unravel_index(score.argmin(),score.shape)
                outcomes.append(dict(sample=sample,replicate=rep,scenario=scenario,strategy=strategy,
                     fitted_k=grid.k[i],fitted_c=grid.c[j],best_gain=np.exp(best_gain),
                     reference_log_gain=reference if strategy=="reference" else "",
                     min_chi2=score[i,j],delta_true=true_score-score[i,j],
                     truth_hit=int(true_score-score[i,j]<=CUTOFF),area=compatible.mean(),
                     lower_3h=np.exp(lo),upper_3h=np.exp(hi),true_3h=np.exp(future_truth),
                     prediction_hit=int(lo<=future_truth<=hi),span_3h=hi-lo))
                if sample=="plaster" and rep==0 and scenario=="common_120":
                    fields[strategy]=delta
    write_csv(out/"gain_readings.csv",observed)
    write_csv(out/"gain_fits.csv",outcomes)
    groups = sorted({(r["sample"],r["scenario"],r["strategy"]) for r in outcomes})
    summary = []
    for sample,scenario,strategy in groups:
        subset = [r for r in outcomes if (r["sample"],r["scenario"],r["strategy"])==(sample,scenario,strategy)]
        summary.append(dict(sample=sample,scenario=scenario,strategy=strategy,n=len(subset),
            truth_hits=sum(r["truth_hit"] for r in subset), prediction_hits=sum(r["prediction_hit"] for r in subset),
            median_area=np.median([r["area"] for r in subset]),
            median_span=np.median([r["span_3h"] for r in subset])))
    write_csv(out/"gain_summary.csv",summary)
    return fields


def plot(out, grid, fields):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1,3,figsize=(11,4),sharey=True)
    fig.subplots_adjust(top=.70,left=.08,right=.98,bottom=.23,wspace=.13)
    fig.text(.08,.91,"One sensor gain changes the inverse problem",size=18,weight="bold")
    fig.text(.08,.81,"Stone-plaster simulation  ·  20% shared gain error  ·  24 h + 6 h",size=11)
    for ax, strategy, label in zip(axes,("fixed","free","reference"),
                                  ("Gain fixed at unity","Gain unconstrained","Reference reading added")):
        delta = fields[strategy]
        ax.contourf(grid.k,grid.c,delta.T,levels=[0,CUTOFF],colors=["#69b5a0"])
        ax.plot(*SAMPLES["plaster"],"+",color="#952619",markersize=12,markeredgewidth=2)
        ax.set(xscale="log",yscale="log",title=label,xlabel="Conductivity  [W m⁻¹ K⁻¹]")
        ax.set_xticks([.15,.3,.6,1.2],labels=[".15",".30",".60","1.20"])
        ax.set_yticks([.4,.7,1.3,2.5],labels=[".4",".7","1.3","2.5"])
        ax.minorticks_off()
    axes[0].set_ylabel("Heat capacity  [MJ m⁻³ K⁻¹]")
    fig.text(.08,.06,"Green: compatible parameters at Δχ² ≤ 5.991.    Red cross: generating material.    Noise realization 0.")
    fig.savefig(out/"calibration.png",dpi=150)
    plt.close(fig)


def run(out, plot_enabled=True):
    grid = Grid(161)
    field = sensitivity(out,grid)
    deviation = scale_demo(out)
    fields = stress(out,grid)
    if plot_enabled:
        plot(out,grid,fields)
    print(f"Analytic gradients on {field.size} nodes: smallest singular value {field.min():.8f}–{field.max():.8f}.")
    print(f"105 scaled material/frequency cases: max absolute log-flux deviation {deviation:.3g}.")
    print("Wrote 3072 stress readings and 576 fits, including free and reference-anchored gain.")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("results"))
    p.add_argument("--no-plots",action="store_true")
    args = p.parse_args()
    run(args.out,not args.no_plots)
