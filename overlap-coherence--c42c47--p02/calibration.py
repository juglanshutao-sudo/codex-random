"""Held-out single-bin null calibration with matched and misspecified spectra."""
import csv
from dataclasses import asdict, replace
from math import ceil
from pathlib import Path
import argparse
import json
import numpy as np
from spectral import Setup, records, segment_fft, coherence
from study import interval

ARMS = (("fit", 421301, 4095, 0.), ("null", 421302, 4096, 0.), ("signal", 421303, 4096, .5))


def values(setup, bins, phi, coupling, count, seed):
    # Null records share exactly the geometry observed by the complete windows.
    setup = replace(setup, n=setup.used_samples)
    rng = np.random.default_rng(np.random.SeedSequence([seed,setup.n]))
    out = np.empty((len(bins),count))
    chunk = max(1, min(128, 1000000//(2*setup.k*setup.length)))
    for start in range(0,count,chunk):
        size = min(chunk,count-start)
        xy = records(rng, size, setup.n, phi, coupling)
        z = segment_fft(xy, setup)
        out[:,start:start+size] = coherence(np.take(z,bins,axis=-1)).T
    if not np.isfinite(out).all():
        raise ValueError("simulated bin fell below numerical resolution")
    return out


def empirical_cutoff(samples, alpha):
    n = len(samples)
    rank = ceil((n + 1)*(1-alpha))
    if rank > n:
        raise ValueError("too few calibration trials for this alpha")
    return float(np.partition(samples,rank-1)[rank-1]), rank


def design():
    for phi in (-.98,0.,.98):
        for hop in (64,32,16):
            yield "factorial", Setup(hop=hop), (1,8,31), phi
    for n in (80,128):
        yield "short", Setup(n=n), (8,), 0.
    for hop in (128,64,32):
        yield "L128", Setup(n=512,length=128,hop=hop,bin=16), (16,), 0.


def rate_fields(indicators):
    count, n = int(indicators.sum()), len(indicators)
    lo,hi = interval(count,n)
    return dict(count=count,n=n,rate=count/n,lo=lo,hi=hi)


def table(path, rows):
    with path.open("x", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def odd_edges(out):
    # Same record order as the independent review; own FFT versus its direct DFT.
    rng = np.random.default_rng(64037)
    bins = (1,8,31)
    base = Setup(n=252,length=63,hop=63)
    totals = {}
    for _ in range(128):
        xy = rng.normal(size=(128,2,252))
        for window in ("boxcar","hann"):
            setup = replace(base, window=window)
            z = np.take(segment_fft(xy,setup),bins,axis=-1)
            rejects = coherence(z) > setup.thresholds()[1]
            totals[window] = totals.get(window,np.zeros(3,dtype=int)) + rejects.sum(axis=0)
    rows = []
    for window, counts in totals.items():
        for b,count in zip(bins,counts):
            setup = replace(base,bin=b,window=window)
            lo,hi=interval(count,16384)
            rows.append(dict(window=window,bin=b,white_impropriety=setup.white_impropriety(),
                             threshold=setup.thresholds()[1],count=count,n=16384,
                             rate=count/16384,lo=lo,hi=hi))
    table(out/"odd_edges.csv",rows)


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    cases, summary = [], []
    archive = {arm:[] for arm,_,_,_ in ARMS}
    for group, setup, bins, phi in design():
        arms = {arm:values(setup,bins,phi,coupling,count,seed)
                for arm,seed,count,coupling in ARMS}
        for j,b in enumerate(bins):
            s = replace(setup,bin=b)
            index = len(cases)
            cutoff,rank = empirical_cutoff(arms["fit"][j],s.alpha)
            keff,a,e = s.thresholds()
            cases.append(dict(index=index,group=group,**asdict(s),phi=phi,k=s.k,k_effective=keff,
                              white_impropriety=s.white_impropriety(),rank=rank,threshold_K=a,
                              threshold_effective=e,threshold_model=cutoff))
            for arm in arms:
                archive[arm].append(arms[arm][j])
            for arm in ("null","signal"):
                for rule,t in [("K",a),("effective",e),("model",cutoff)]:
                    fields = rate_fields(arms[arm][j]>t)
                    status = "power"
                    if arm=="null":
                        lo,hi=fields["lo"],fields["hi"]
                        status = "outside" if lo>.065 or hi<.035 else "inside" if lo>=.035 and hi<=.065 else "uncertain"
                    summary.append(dict(index=index,arm=arm,rule=rule,threshold=t,**fields,calibration=status))
    table(out/"conditions.csv",cases)
    table(out/"heldout.csv",summary)
    np.savez_compressed(out/"scores.npz",**{k:np.stack(v) for k,v in archive.items()})
    def lookup(phi,b,hop):
        return next(r for r in cases if r["group"]=="factorial" and
                    (r["phi"],r["bin"],r["hop"])==(phi,b,hop))
    miss = []
    for phi in (-.98,.98):
        for b in (1,8,31):
            for h in (64,32,16):
                target, source = lookup(phi,b,h), lookup(0.,b,h)
                cutoff = source["threshold_model"]
                miss.append(dict(phi=phi,bin=b,hop=h,test_index=target["index"],fit_index=source["index"],
                                 threshold=cutoff,**rate_fields(archive["null"][target["index"]]>cutoff)))
    table(out/"misspecified.csv",miss)
    diffs = []
    for phi in (-.98,0.,.98):
        for b in (1,8,31):
            left,right = lookup(phi,b,64),lookup(phi,b,16)
            for arm in ("signal","null"):
                x,y = [archive[arm][r["index"]]>r["threshold_model"] for r in (left,right)]
                d = y.astype(float)-x
                se = d.std(ddof=1)/np.sqrt(len(d))
                diffs.append(dict(phi=phi,bin=b,arm=arm,base_index=left["index"],overlap_index=right["index"],
                                overlap_only=int((y & ~x).sum()),base_only=int((x & ~y).sum()),n=len(d),
                                difference=d.mean(),se=se,normal_lo=d.mean()-1.96*se,normal_hi=d.mean()+1.96*se))
    table(out/"paired.csv",diffs)
    (out/"arms.json").write_text(json.dumps(ARMS,indent=2)+"\n")
    odd_edges(out)
    plot(cases,summary,out/"heldout.png")


def plot(cases, summary, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    rows = {(r["index"],r["arm"],r["rule"]):r for r in summary}
    fig, axes = plt.subplots(1,3,figsize=(12,4.2),layout="constrained",sharey=True)
    choices = [(0.,8,"White noise · bin 8"),(.98,1,"AR(+.98) · bin 1"),(-.98,31,"AR(−.98) · bin 31")]
    for ax,(phi,b,title) in zip(axes,choices):
        matches=[r for r in cases if r["group"]=="factorial" and r["phi"]==phi and r["bin"]==b]
        x=[100*(1-r["hop"]/r["length"]) for r in matches]
        ax.axhspan(.035,.065,color="#e2f1e9")
        ax.axhline(.05,lw=1,ls=":",color="#387459")
        for key,color,marker,label in [("K","#aa4a31","o","Actual K"),("effective","#244d82","s","Effective K"),("model","#247a63","^","Matched null")]:
            vals=[rows[(r["index"],"null",key)] for r in matches]
            p=np.array([v["rate"] for v in vals])
            errs=np.array([[v["rate"]-v["lo"] for v in vals],[v["hi"]-v["rate"] for v in vals]])
            ax.errorbar(x,p,yerr=errs,fmt=marker+"-",ms=4,lw=1.6,capsize=3,color=color,label=label)
        ax.set(title=title,xlabel="Window overlap",xticks=[0,50,75],xticklabels=["0%","50%","75%"],ylim=(0,.45))
        ax.spines[["top","right"]].set_visible(False)
    axes[0].yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    axes[0].set_ylabel("False positive rate / independent holdout")
    axes[0].legend(frameon=False,loc="upper left")
    fig.suptitle("Welch coherence  /  Calibrating against the assumed null spectrum",fontsize=15)
    fig.savefig(path,dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path,help="new output directory")
    args=p.parse_args()
    try:
        run(args.out)
    except (OSError,ValueError) as exc:
        p.exit(2,f"error: {exc}\n")
