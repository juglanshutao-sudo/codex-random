"""Paired noisy linear equalizers. Both consume the same finite time-domain window."""
import argparse
from decimal import Decimal
import json
from pathlib import Path

import numpy as np

from experiment import single_config
from receiver import CHANNELS, Transmission, qpsk
from study import SEEDS, save_table

N = 32
CP = 8
NOISE_TRIALS = 64
CHANNEL_NAMES = ("flat", "strong", "deep", "null")
OFFSETS = (-5, -4, 0, 1)
SNRS = (10, 25, 40)


def unit_noise(n, cp, data_seed, draw):
    """Continuous complex noise; one unit variance per bin after the unnormalized FFT."""
    if not 0 <= draw < 2**64:
        raise ValueError("noise draw ID must be in [0, 2^64)")
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([20261202,data_seed,draw])))
    pair = rng.standard_normal((3*(n+cp)+n, 2))
    return (pair[:,0]+1j*pair[:,1])/np.sqrt(2*n)


def power(vector):
    return np.sum(abs(vector)**2, axis=-1)


def cross(first, second):
    return 2*np.sum((first.conj()*second).real, axis=-1)


def score(tx, offset, snr_db, noise):
    """Observed and expected error powers conditional on three particular symbols.

    noise has shape (trials, recorded stream length) and unit post-FFT variance.
    All error powers are divided by target energy on the retained bin set.
    """
    if not np.isfinite(snr_db) or not -40 <= snr_db <= 160:
        raise ValueError("input Es/N0 must be finite and between -40 and 160 dB")
    n0 = 10.0**(-snr_db/10)
    observed = tx.observe(offset,0)
    active = tx.active
    k = tx.bins[active]
    h, x = tx.h[active], tx.target[active]
    energy = power(x)
    start = tx.nominal+offset
    rotation = np.exp(2j*np.pi*k*offset/tx.n)
    y = observed.observed[active]/rotation
    interference = y-h*x
    # All estimators see the same FFT of the same absolute time samples.
    w = np.fft.fft(noise[:,start:start+tx.n],axis=-1)[:,active]*np.sqrt(n0)/rotation
    denominator_all = power(tx.target)
    erasure_loss = power(tx.target[~active])
    options = {"zf": 1/h, "regularized": h.conj()/(abs(h)**2+n0)}
    outputs = {}
    for name, g in options.items():
        bias = (g*h-1)*x
        boundary = g*interference
        deterministic = bias+boundary
        filtered_noise = g*w
        error = g*(y+w)-x
        active_mse = power(error)/energy
        noise_mse = power(filtered_noise)/energy
        cross_noise = cross(deterministic, filtered_noise)/energy
        bias_mse = power(bias)/energy
        boundary_mse = power(boundary)/energy
        cross_boundary = cross(bias, boundary)/energy
        total_terms = bias_mse+boundary_mse+cross_boundary+noise_mse+cross_noise
        noise_var = n0*abs(g)**2
        expected = float((power(deterministic)+noise_var.sum())/energy)
        with np.errstate(over="ignore"):
            variance = float(np.sum(noise_var**2+2*noise_var*abs(deterministic)**2)/energy**2)
        if not np.isfinite(variance):
            # Squaring a per-bin power may overflow even when normalization makes
            # the final result representable. Re-evaluate only that exceptional case.
            denom = Decimal.from_float(float(energy)) ** 2
            terms = ((Decimal.from_float(float(v)), Decimal.from_float(float(b)))
                     for v, b in zip(noise_var, abs(deterministic)**2))
            extended = sum(v * (v + 2*b) for v, b in terms) / denom
            variance = float(extended)
            if not np.isfinite(variance):
                variance = None
        outputs[name] = {
            "bias_mse": float(bias_mse), "boundary_mse": float(boundary_mse),
            "bias_boundary_cross": float(cross_boundary), "expected_mse": expected,
            "expected_noise_mse": float(noise_var.sum()/energy), "conditional_variance": variance,
            "noise_mse": noise_mse, "signal_noise_cross": cross_noise, "active_mse": active_mse,
            "all_bin_mse": (energy*active_mse+erasure_loss)/denominator_all,
            "closure_scaled": abs(total_terms-active_mse)/np.maximum(1,active_mse),
        }
    return outputs


def scalar_row(stats, index):
    return {key: None if value is None else float(value[index] if np.ndim(value) else value)
            for key,value in stats.items()}


def summarize(rows):
    groups={}
    for row in rows:
        key=tuple(row[k] for k in ("channel","offset","snr_db","equalizer"))
        groups.setdefault(key,[]).append(row)
    output=[]
    for key,sub in groups.items():
        m=len(sub)
        measured=float(np.mean([r["active_mse"] for r in sub]))
        expected=float(np.mean([r["expected_mse"] for r in sub]))
        se=float(np.sqrt(sum(r["conditional_variance"] for r in sub))/m)
        output.append(dict(zip(("channel","offset","snr_db","equalizer"),key))
                      | dict(trials=m, usable_bins=sub[0]["usable_bins"],
                             safe=sub[0]["safe"], mean_mse=measured, rms_evm=measured**.5,
                             expected_mse=expected, analytic_se=se,
                             deviation_se=(measured-expected)/se,
                             mean_all_bin_mse=float(np.mean([r["all_bin_mse"] for r in sub]))))
    return output


def run(folder):
    folder.mkdir(parents=True,exist_ok=True)
    rows=[]
    max_safe_analytic_gap=0.0
    for seed in SEEDS:
        symbols=qpsk(N,seed)
        stream=np.stack([unit_noise(N,CP,seed,draw) for draw in range(NOISE_TRIALS)])
        for channel in CHANNEL_NAMES:
            tx=Transmission(symbols,CP,CHANNELS[channel])
            for offset in OFFSETS:
                safe=tx.safe[0]<=offset<=tx.safe[1]
                for snr in SNRS:
                    scores=score(tx,offset,snr,stream)
                    for name,s in scores.items():
                        if safe:
                            v=10.0**(-snr/10)
                            p=abs(tx.h[tx.active])**2
                            exact=np.mean(v/p if name=="zf" else v/(p+v))
                            max_safe_analytic_gap=max(max_safe_analytic_gap,abs(s["expected_mse"]-exact))
                        shared=dict(n=N,cp=CP,channel=channel,offset=offset,snr_db=snr,
                                    data_seed=seed,equalizer=name,safe=safe,usable_bins=int(tx.active.sum()))
                        for draw in range(NOISE_TRIALS):
                            rows.append(shared | dict(noise_draw=draw) | scalar_row(s,draw))
    grouped=summarize(rows)
    worst_closure=max(r["closure_scaled"] for r in rows)
    worst_deviation=max(abs(r["deviation_se"]) for r in grouped)
    summary=dict(trial_pairs=len(rows)//2, estimator_rows=len(rows),groups=len(grouped),
                 draws_per_data_seed=NOISE_TRIALS,data_seeds=SEEDS,
                 max_scaled_power_closure=worst_closure,
                 max_safe_analytic_gap=float(max_safe_analytic_gap),
                 max_abs_deviation_in_analytic_standard_errors=worst_deviation,
                 passed=bool(worst_closure<1e-10 and max_safe_analytic_gap<1e-12 and worst_deviation<6))
    save_table(folder/"paired_noise.csv.gz",rows)
    save_table(folder/"groups.csv",grouped)
    (folder/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    draw_figure(folder/"noise-frontier.png",grouped)
    if not summary["passed"]:
        raise ValueError("expected-value or decomposition check failed; see summary.json")
    return summary


def draw_figure(path,grouped):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4.9),sharey=True)
    fig.subplots_adjust(left=.09,right=.97,top=.77,bottom=.25,wspace=.12)
    fig.text(.09,.936,"Noise gain at the edge of the prefix",fontsize=21,weight="bold")
    fig.text(.09,.855,"Direct tap 1, delayed tap 0.99    /    32 retained carriers    /    256 paired draws per point",fontsize=10)
    for ax,offset in zip(axes,(-4,-5)):
        for name,color,marker in (("zf","#007179","o"),("regularized","#a74226","s")):
            rr=[r for r in grouped if r["channel"]=="deep" and r["offset"]==offset and r["equalizer"]==name]
            ax.plot(SNRS,[r["expected_mse"] for r in rr],color=color,alpha=.85)
            ax.scatter(SNRS,[r["mean_mse"] for r in rr],marker=marker,color=color,s=40,
                       label="Zero forcing" if name=="zf" else "Regularized",zorder=3)
        ax.set(yscale="log",xticks=SNRS,xlim=(8,42),xlabel="Input-reference Es/N₀ (dB)",
               title=f"{'Safe endpoint' if offset==-4 else 'One sample early'}   δ = {offset}")
        ax.grid(axis="y",color="#d4dade",lw=.6)
        ax.spines[["right","top"]].set_visible(False)
    axes[0].set_ylabel("Mean squared error on retained carriers")
    axes[0].legend(frameon=False,fontsize=9)
    fig.text(.09,.09,"Markers: paired measurements. Lines: conditional noise expectations evaluated at three SNRs.",fontsize=10)
    fig.text(.09,.036,"Complex AWGN; zero CFO; channel and noise variance known. Both estimators share each received window.",fontsize=9,color="#42515c")
    fig.savefig(path,dpi=145)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_subparsers(dest="command",required=True)
    study=group.add_parser("study",help="run all fixed paired comparisons")
    study.add_argument("--out",required=True,type=Path)
    compare=group.add_parser("compare",help="compare a single shared noisy observation")
    compare.add_argument("--n",default=32,type=int)
    compare.add_argument("--cp",default=8,type=int)
    compare.add_argument("--offset",default=-4,type=int)
    compare.add_argument("--seed",default=7,type=int)
    compare.add_argument("--draw",default=0,type=int)
    compare.add_argument("--snr-db",default=25,type=float)
    channels=compare.add_mutually_exclusive_group()
    channels.add_argument("--channel",choices=CHANNELS)
    channels.add_argument("--tap",action="append")
    args=parser.parse_args()
    try:
        if args.command=="study":
            result=run(args.out)
        else:
            tx,config=single_config(args)
            noise=unit_noise(tx.n,tx.cp,args.seed,args.draw)[None,:]
            stats=score(tx,args.offset,args.snr_db,noise)
            result=config | dict(offset=args.offset,snr_db=args.snr_db,noise_draw=args.draw,
                                 usable_bins=int(tx.active.sum()),safe=tx.safe[0]<=args.offset<=tx.safe[1],
                                 equalizers={k:scalar_row(v,0) for k,v in stats.items()})
            for equalizer in result["equalizers"].values():
                if equalizer["conditional_variance"] is None:
                    equalizer["conditional_variance_status"] = "exceeds_float64_range"
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError) as err:
        parser.exit(2,f"error: {err}\n")


if __name__=="__main__":
    main()
