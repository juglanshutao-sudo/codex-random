"""Paired benchmark and residual profiles for fitting an unknown pulse start."""
import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

from flash import record
from inverse import FO_HALF, box, estimates, normalize
from joint import fit_clock
from study import REGIMES, WIDTHS

THICKNESS, ALPHA = 1., 10.
IDEAL = FO_HALF*THICKNESS**2/ALPHA


def save(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def profile(t, y, width, label):
    """Minimize each fixed-rate loss over trigger time, using a coarse search
    then scalar refinement around the best bracket, independent of joint fit.
    """
    norm = normalize(t, y)
    offsets = np.linspace(t[0], t[-1], 81)
    rows = []
    for alpha in np.geomspace(2, 50, 81):
        rate = alpha/THICKNESS**2
        def mse(offset):
            residual = box((t-offset)*rate, width*rate)-norm
            return np.mean(residual**2)
        costs = [mse(s) for s in offsets]
        k = int(np.argmin(costs))
        lo, hi = offsets[max(0,k-1)], offsets[min(len(offsets)-1,k+1)]
        fit = minimize_scalar(mse, bounds=(lo, hi), method="bounded", options={"xatol":1e-11})
        best_offset, best_loss = min(((fit.x,fit.fun),(offsets[k],costs[k])),key=lambda pair: pair[1])
        rows.append(dict(case=label, alpha_mm2_s=alpha, best_offset_s=best_offset, mse=best_loss))
    return rows


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    cases = [(name,w,dt,noise,shift) for name,(dt,noise,shift) in REGIMES.items() for w in WIDTHS]
    cases += [("sparse",w,1.,.04,.6) for w in (0,12)]
    trials, groups, profiles = [], [], []
    for regime, w, dt, noise, offset in cases:
        width = w*IDEAL
        t, clean, _ = record(THICKNESS, ALPHA, width, dt*IDEAL, offset*IDEAL, 0, 0)
        condition = []
        for seed in range(32):
            y = clean + np.random.default_rng(seed).normal(0, noise, len(t))
            old = estimates(t, y, THICKNESS, width)
            joint = fit_clock(t, y, THICKNESS, width, old["box_fit"])
            errors = {}
            for name, val in dict(old, joint=joint["alpha_mm2_s"]).items():
                errors[name] = ((val/ALPHA-1)*100 if val is not None and np.isfinite(val) else None)
            row = dict(regime=regime, w=w, dt_over_half=dt, noise_sd=noise,
                       truth_offset_over_half=offset, truth_mm2_s=ALPHA, seed=seed, **errors,
                       estimated_offset_over_half=(joint["offset_s"]/IDEAL if joint["offset_s"] is not None else None),
                       status=joint["status"], reason=joint["reason"], cosine=joint["sensitivity_cosine"],
                       local_log_alpha_se=joint["log_alpha_local_se"], rise_samples=joint["rise_samples"])
            condition.append(row)
            if seed==0 and ((regime=="early" and w==.5) or (regime=="sparse" and w==12)):
                profiles.extend(profile(t, y, width, regime))
        trials.extend(condition)
        group = dict(regime=regime,w=w,n_trials=len(condition))
        for name in ("onset","centroid","box_fit","joint"):
            errors = [r[name] for r in condition if r[name] is not None]
            group[name+"_n"] = len(errors)
            group[name+"_p95_abs_pct"] = np.percentile(np.abs(errors),95) if errors else None
        clock_errors = [r["estimated_offset_over_half"]-offset for r in condition if r["estimated_offset_over_half"] is not None]
        group.update(weak=sum(r["status"]=="weak" for r in condition),
                     unresolved=sum(r["status"]=="unresolved" for r in condition),
                     offset_p95_abs_over_half=np.percentile(np.abs(clock_errors),95) if clock_errors else None)
        groups.append(group)
    save(out/"trials.csv",trials)
    save(out/"groups.csv",groups)
    save(out/"profiles.csv",profiles)
    plot(out,profiles,groups)
    print(f"{len(cases)} conditions, {len(trials)} paired records; {len(profiles)} profile evaluations")


def plot(out, profiles, groups):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (left,right) = plt.subplots(1,2,figsize=(10,4.2),layout="constrained")
    for regime,color in [("early","#166e73"),("late","#a05219")]:
        block = [r for r in groups if r["regime"]==regime]
        for method,style in [("box_fit","--"),("joint","-")]:
            left.plot(range(len(block)),[r[method+"_p95_abs_pct"] for r in block],
                      style,marker="o",ms=3,c=color,label=f"{regime}, {'fixed' if method=='box_fit' else 'joint'}")
    left.set_xticks(range(len(WIDTHS)),[str(w) for w in WIDTHS],rotation=30)
    left.set(xlabel="Pulse duration / ideal half-time", ylabel="95th percentile |α error|  (%)",
             title="Trigger shifted by ±0.12 half-times")
    left.legend(fontsize=8,ncol=2)
    for label,color in [("early","#166e73"),("sparse","#a05219")]:
        block = [r for r in profiles if r["case"]==label]
        costs = np.array([r["mse"] for r in block])
        right.plot([r["alpha_mm2_s"] for r in block],costs/costs.min(),color=color,label=label)
    right.set(xscale="log",yscale="log",xlabel="Fixed diffusivity  (mm²/s)",
              ylabel="Profile MSE / grid minimum",title="Best trigger offset at each fixed α")
    right.axvline(ALPHA,color="0.45",ls=":",label="truth")
    right.legend(fontsize=8)
    for ax in (left,right):
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.2)
    fig.savefig(out/"joint.png",dpi=150)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("joint-output"))
    run(parser.parse_args().out)

