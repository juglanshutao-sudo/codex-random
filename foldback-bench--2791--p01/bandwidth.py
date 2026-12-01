"""Measured transition bands and a bandwidth-matched external polyphase baseline."""
import csv
from functools import partial
from math import ceil, gcd

import numpy as np
from scipy.optimize import brentq
from scipy.signal import firwin, resample_poly

from foldback import METHODS, converter, folded_hz, measure, tone_probe


def study_grid(source, target):
    fractions = [p/1000 for p in (*range(400, 681, 20), *range(700, 1051, 5), *range(1060, 1601, 10))]
    snap = lambda f: round(f*target/10)*5
    grid = {snap(f): "extended" for f in fractions}
    stops = (1.02, 1.045, 1.065) if target == 44100 else (1.15, 1.3125, 1.625)
    grid.update({snap(f): "v1" for f in (.2,.5,.75,.9,.98,*stops)})
    return {f: grid[f] for f in sorted(grid) if f < source/2 and f != target/2}


def crossing(ordered, get_db):
    """First observed down-crossing. The returned bracket encloses the -3 dB edge."""
    for (low, low_db), (high, high_db) in zip(ordered, ordered[1:]):
        if low_db > -3 >= high_db:
            while high-low > 1:
                mid = (low+high)/2
                if get_db(mid) > -3:
                    low = mid
                else:
                    high = mid
            return low, high
    return ordered[-1][0], None


def matched_filter(source, target, shared_edge):
    """Design the external baseline at the upsampled frequency; match main-component edge."""
    divisor = gcd(source, target)
    up, down = target//divisor, source//divisor
    size, high_rate = 64*down+1, source*up
    offsets = np.arange(size)-size//2
    carrier = np.cos(2*np.pi*shared_edge/high_rate*offsets)
    def taps(cutoff):
        return firwin(size, cutoff, fs=high_rate, window=("kaiser",8.6))
    def error(cutoff):
        return np.dot(taps(cutoff),carrier) - 10**(-3/20)
    cutoff = brentq(error, .65*target/2, .999*target/2, xtol=.0001)
    return cutoff, taps(cutoff)


def scipy_probe(source, target, taps, hz, phase):
    divisor = gcd(source, target)
    up, down = target//divisor, source//divisor
    # A whole number of rational periods aligns the negative guard with target sample 0.
    guard = down*ceil((len(taps)/(2*up)+2)/down)
    frames = target//5
    n = np.arange(-guard, ceil(frames*down/up)+guard)
    x = .5*np.sin(2*np.pi*hz*n/source + phase)
    y = resample_poly(x,up,down,window=taps)
    start = guard*up//down
    output = folded_hz(hz,target)
    tone, total = measure(y[start:start+frames], target, output, .5)
    return dict(source_hz=source,target_hz=target,input_hz=hz,output_hz=output,
                phase_rad=phase,method="scipy-matched",tone_db=tone,total_db=total)


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def method_measurements(source, target, phase, method, get):
    grid = study_grid(source,target)
    sampled = [dict(grid_id=tag,**get(hz,phase)) for hz,tag in grid.items()]
    ordered = [(r["input_hz"],r["tone_db"]) for r in sampled if r["input_hz"] < target/2]
    def refine(hz):
        row = dict(grid_id="edge-refine",**get(hz,phase))
        sampled.append(row)
        return row["tone_db"]
    low, high = crossing(ordered,refine)
    stop = [r for r in sampled if r["input_hz"] > target/2]
    max_rms = max(stop,key=lambda r:r["total_db"])
    max_tone = max(stop,key=lambda r:r["tone_db"])
    summary = dict(source_hz=source,target_hz=target,phase_rad=phase,method=method,
                   lower_hz=low,upper_hz=high,edge_status="observed" if high else "right-censored",
                   max_stop_rms_db=max_rms["total_db"],max_stop_rms_hz=max_rms["input_hz"],
                   max_stop_tone_db=max_tone["tone_db"],max_stop_tone_hz=max_tone["input_hz"])
    return sampled, summary


def draw_tradeoff(out, measurements):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"linear":"#9b5319", "short":"#6956a5", "long":"#00746b", "scipy-matched":"#24344a"}
    labels = {"linear":"Linear", "short":"Hann · short", "long":"Hann · long", "scipy-matched":"Kaiser · matched"}
    fig, axes = plt.subplots(1,2,figsize=(9.1,3.7),layout="constrained")
    for method,color in colors.items():
        series = [r for r in measurements if (r["source_hz"],r["target_hz"],r["phase_rad"],r["method"])
                  == (48000,16000,.19,method) and r["grid_id"] != "edge-refine"]
        for ax,col in zip(axes,("tone_db","total_db")):
            ax.plot([r["input_hz"]/1000 for r in series], [r[col] for r in series], color=color,
                    ls="--" if method=="scipy-matched" else "-", lw=1.7, label=labels[method])
    axes[0].set(xlim=(6.5,7.65),ylim=(-9,.8),title="Passband edge",ylabel="Main tone gain (dB)")
    axes[0].axhline(-3,color="#6a6a6a",lw=.9,ls=":")
    axes[1].set(xlim=(7.25,8.6),ylim=(-105,5),title="Transition and foldback",ylabel="Total output RMS gain (dB)")
    axes[1].axvline(8,color="#6a6a6a",lw=.9,ls=":")
    for ax in axes:
        ax.grid(alpha=.17)
        ax.set_xlabel("Input frequency (kHz)")
    axes[0].legend(frameon=False,fontsize=8,loc="lower left")
    fig.suptitle("48 → 16 kHz    |    bandwidth-matched comparison")
    fig.savefig(out/"bandwidth.png",dpi=160)
    plt.close(fig)


def run_study(out, rates, phases):
    measurements, summaries = [], []
    for source,target in rates:
        shared = None
        for method in (*METHODS,"scipy-matched"):
            if method == "scipy-matched":
                cutoff, taps = matched_filter(source,target,shared)
                get = partial(scipy_probe,source,target,taps)
                taps_per_output = len(taps)/(target//gcd(source,target))
            else:
                cutoff = None if method=="linear" else .91*target/2
                get = partial(tone_probe,source,target,method=method)
                taps_per_output = len(converter(source,target,method).offsets)
            for phase in phases:
                rows, summary = method_measurements(source,target,phase,method,get)
                summary.update(cutoff_hz=cutoff,mean_taps_per_output=taps_per_output)
                if method == "long" and phase == phases[0]:
                    shared = (summary["lower_hz"] + summary["upper_hz"])/2
                measurements.extend(rows)
                summaries.append(summary)
    write_table(out/"bandwidth.csv", measurements)
    write_table(out/"bandwidth-summary.csv", summaries)
    draw_tradeoff(out, measurements)
    print(f"Bandwidth study: {len(measurements)} tone measurements, {len(summaries)} edge/stop rows.")
