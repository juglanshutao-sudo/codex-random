"""Pointwise coverage of Welch spectral-density intervals on fixed-length records."""
import argparse
import csv
import gzip
import json
import math
import platform
import tempfile
from pathlib import Path

import numpy as np
import scipy
from scipy import signal, stats

from tail_reference import compare_tail_laws, eigenvalues

N, L, FS = 1024, 128, 128.0
BINS = np.array([0, 1, 19, L // 2])
PROCESSES = {"white": 0.0, "ar98": 0.98}
OVERLAPS = (0, 50, 75, 87.5)
WINDOWS = ("boxcar", "hann")


def simulate(normal, phi):
    """Start the unit-variance Gaussian AR process in its stationary law."""
    if phi == 0:
        return normal
    innovations = normal.copy()
    innovations[:, 1:] *= math.sqrt(1 - phi**2)
    return signal.lfilter([1.0], [1.0, -phi], innovations, axis=-1)


def estimate(records, window, hop, bins):
    segments = np.lib.stride_tricks.sliding_window_view(records, len(window), axis=-1)[:, ::hop]
    transformed = np.fft.rfft(segments * window, axis=-1)[:, :, bins]
    scale = sidedness(bins) / (FS * (window @ window))
    return np.mean(abs(transformed)**2, axis=1) * scale


def sidedness(bins):
    return np.where((bins == 0) | (bins == L // 2), 1, 2)


def independent_and_overlap(window, hop, k):
    count = 1 + (N - L) // hop
    penalty = 1.0
    for j in range(1, min(count, 1 + (L - 1) // hop)):
        lag = j * hop
        corr = window[lag:] @ window[:-lag] / (window @ window)
        penalty += 2 * (1 - j/count) * corr**2
    base = count if k in (0, L // 2) else 2 * count
    return base, base / penalty


def gaussian_moments(window, hop, k, phi):
    """Exact mean and variance for the simulated stationary covariance, by Isserlis."""
    count = 1 + (N - L) // hop
    sample = np.arange(L)
    angle = 2*np.pi*k*sample/L
    projection = window * np.stack([np.cos(angle), np.sin(angle)])
    scale = sidedness(k) / (FS * (window @ window))
    lag = sample[:, None] - sample[None, :]
    weighted_sum = 0.0
    for j in range(count):
        if phi == 0 and j*hop >= L:
            break
        cov = phi ** np.abs(lag - j*hop)
        block = projection @ cov @ projection.T
        if j == 0:
            mean = scale * np.trace(block)
        weight = 1 if j == 0 else 2*(1-j/count)
        weighted_sum += weight * np.sum(block**2)
    variance = 2 * scale**2 * weighted_sum / count
    return mean, variance


def true_density(k, phi):
    omega = 2*np.pi*k/L
    return sidedness(k) * (1-phi**2) / (FS * (1 + phi**2 - 2*phi*np.cos(omega)))


def intervals(values, dof):
    low, high = stats.chi2.ppf([0.025, 0.975], dof)
    return values*dof/high, values*dof/low


def wilson(hits, n):
    z = stats.norm.ppf(.975)
    p = hits/n
    center = (p + z*z/(2*n)) / (1+z*z/n)
    radius = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1+z*z/n)
    return (0.0 if hits == 0 else center-radius, 1.0 if hits == n else center+radius)


def measurements(records, seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    sets = {}
    for name in PROCESSES:
        for window_name in WINDOWS:
            for overlap in OVERLAPS:
                sets[name, window_name, overlap] = np.empty((records, len(BINS)))
    # Pair designs on each record, keep chunk size independent of sample count.
    for offset in range(0, records, 64):
        count = min(64, records-offset)
        normal = rng.standard_normal((count, N))
        for name, phi in PROCESSES.items():
            data = simulate(normal, phi)
            for window_name in WINDOWS:
                window = signal.get_window(window_name, L, fftbins=True)
                for ov in OVERLAPS:
                    hop = int(L * (1-ov/100))
                    sets[name, window_name, ov][offset:offset+count] = estimate(data, window, hop, BINS)
    return sets


def summarize(sets):
    rows = []
    for (name, win, ov), estimates in sets.items():
        window = signal.get_window(win, L, fftbins=True)
        hop = int(L * (1-ov/100))
        count = 1 + (N-L)//hop
        for col, k in enumerate(BINS):
            phi = PROCESSES[name]
            point = true_density(k, phi)
            mean, var = gaussian_moments(window, hop, k, phi)
            values = estimates[:, col]
            naive, overlap = independent_and_overlap(window, hop, k)
            methods = {"independent": naive, "overlap": overlap, "known_covariance": 2*mean**2/var}
            if k in (0, L//2):
                methods["interior_dof_at_endpoint"] = 2*overlap
            for method, dof in methods.items():
                lower, upper = intervals(values, dof)
                for target, truth in (("point", point), ("window_mean", mean)):
                    hits = int(np.count_nonzero((lower <= truth) & (truth <= upper)))
                    total = len(values)
                    wil_low, wil_high = wilson(hits, total)
                    upper_below = int(np.count_nonzero(upper < truth))
                    lower_above = int(np.count_nonzero(lower > truth))
                    below_ci = wilson(upper_below, total)
                    above_ci = wilson(lower_above, total)
                    rows.append(dict(process=name, window=win, overlap_pct=ov, hop=hop,
                        segments=count, bin=int(k), frequency_hz=k*FS/L, method=method,
                        target=target, truth=truth, dof=dof, hits=hits, trials=total,
                        coverage=hits/total, mc_low=wil_low, mc_high=wil_high,
                        upper_below_truth=upper_below, upper_below_mc_low=below_ci[0],
                        upper_below_mc_high=below_ci[1], lower_above_truth=lower_above,
                        lower_above_mc_low=above_ci[0], lower_above_mc_high=above_ci[1],
                        mean_width=np.mean(upper-lower), mean_psd=np.mean(values),
                        expected_psd=mean, true_point_psd=point, expected_variance=var,
                        empirical_variance=np.var(values, ddof=1)))
    return rows


def row_at(rows, proc, win, ov, k, method, target="point"):
    return next(r for r in rows if (r["process"], r["window"], r["overlap_pct"], r["bin"],
        r["method"], r["target"]) == (proc, win, ov, k, method, target))


def tail_audit(out, sets):
    rows = []
    for process, win, ov, k in [("white","boxcar",0,19), ("white","hann",75,19), ("ar98","hann",75,0)]:
        window = signal.get_window(win, L, fftbins=True)
        hop = int(L*(1-ov/100))
        phi = PROCESSES[process]
        eigen = eigenvalues(window, hop, k, phi, N, FS)
        targets = {"window_mean":eigen.sum()}
        if phi:
            targets["point"] = true_density(k, phi)
        sample = sets[process,win,ov][:,list(BINS).index(k)]
        for name, value in targets.items():
            for report in compare_tail_laws(sample, eigen, value):
                for direction in ("upper_below", "lower_above"):
                    low, high = wilson(report["empirical_"+direction], len(sample))
                    report[direction+"_mc_low"] = low
                    report[direction+"_mc_high"] = high
                rows.append(dict(process=process, window=win, overlap_pct=ov, bin=k, target=name, **report))
    with (out/"tail_reference.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def write_results(out, rows, sets, seed, trials, raw):
    out.mkdir(parents=True, exist_ok=True)
    with (out/"coverage.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    key = ("white", "hann", 75)
    values = sets[key][:, list(BINS).index(19)]
    naive = row_at(rows, *key, 19, "independent")
    fixed = row_at(rows, *key, 19, "overlap")
    raw_columns = [np.arange(trials), values, *intervals(values, naive["dof"]), *intervals(values, fixed["dof"])]
    with gzip.GzipFile(filename=str(out/"primary_trials.csv.gz"), mode="wb", mtime=0) as f:
        np.savetxt(f, np.column_stack(raw_columns), delimiter=",", fmt=["%d"]+["%.17g"]*5,
            header="trial,psd,independent_lower,independent_upper,overlap_lower,overlap_upper", comments="")
    if raw:
        np.savez_compressed(out/"all_estimates.npz", bins=BINS, **{
            f"{p}_{w}_{ov:g}": v for (p, w, ov), v in sets.items()})
    truth = naive["truth"]
    def covered(interval):
        lo, hi = interval
        return (lo <= truth) & (truth <= hi)
    baseline = covered(intervals(values, naive["dof"]))
    corrected = covered(intervals(values, fixed["dof"]))
    difference = corrected.astype(int) - baseline.astype(int)
    paired = {"overlap_only":int(np.sum(difference == 1)), "independent_only":int(np.sum(difference == -1)),
              "paired_gain_pp_se":float(100*np.std(difference, ddof=1)/math.sqrt(trials))}
    passed = .93 <= fixed["coverage"] <= .97 and fixed["coverage"]-naive["coverage"] >= .03
    summary = {"records":trials, "seed":seed, "generator":"PCG64", "record_samples":N,
        "segment_samples":L, "sample_rate_hz":FS, "confidence":.95, "detrend":False,
        "white_hann75_bin19":{"independent":naive["coverage"],"overlap":fixed["coverage"],
        "gain_pp":100*(fixed["coverage"]-naive["coverage"]), "criterion_met":bool(passed)},
        "paired_primary":paired,
        "preregistered_run": trials == 4096 and seed == 24681,
        "versions":{"python":platform.python_version(), "numpy":np.__version__, "scipy":scipy.__version__},
        "same_records_across_designs":True}
    (out/"study.json").write_text(json.dumps(summary, indent=2)+"\n")
    return summary


def make_figure(out, rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10, "axes.spines.top":False,
                         "axes.spines.right":False, "axes.titlelocation":"left", "svg.hashsalt":"welch-coverage"})
    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.6))
    fig.subplots_adjust(top=.75, bottom=.21, left=.065, right=.99, wspace=.37)
    fig.text(.065,.94,"How often does a 95% Welch interval cover the target?",fontsize=20, weight="bold")
    total = rows[0]["trials"]
    fig.text(.065,.865,f"{total:,} paired Gaussian records   /   1,024 samples per record   /   128-sample segments")
    colors = {"independent":"#a04625","overlap":"#006d77"}
    for ax, win in zip(axes[:2], WINDOWS):
        for method, color in colors.items():
            points = [row_at(rows,"white",win,o,19,method) for o in OVERLAPS]
            y = np.array([p["coverage"]*100 for p in points])
            lo = y-np.array([p["mc_low"]*100 for p in points])
            hi = np.array([p["mc_high"]*100 for p in points])-y
            ax.errorbar(OVERLAPS,y,yerr=[lo,hi],color=color,marker="o",capsize=3,
                        label="Count segments" if method=="independent" else "Correct overlap")
        ax.set(title=f"White noise  /  {win.capitalize()}", xlabel="Segment overlap (%)",
               xticks=OVERLAPS, ylim=(48,101))
        ax.axhline(95,color="#777",ls=":",lw=1)
        ax.grid(axis="y",alpha=.18)
    axes[0].set_ylabel("Pointwise coverage (%)")
    axes[0].legend(loc="lower left",frameon=False)
    ax=axes[2]
    for j, (target,label,color) in enumerate([("point","True point PSD","#733f7a"),
                                      ("window_mean","Window mean","#24795b")]):
        points=[row_at(rows,"ar98","hann",75,k,"overlap",target) for k in BINS]
        pos=np.arange(len(BINS))+(j-.5)*.33
        y=np.array([p["coverage"]*100 for p in points])
        ax.bar(pos,y,width=.31,color=color,label=label)
        ax.errorbar(pos,y,yerr=[y-np.array([p["mc_low"]*100 for p in points]),
             np.array([p["mc_high"]*100 for p in points])-y],fmt="none",color="#333",capsize=2)
    ax.set(title="AR(1), 0.98  /  Hann at 75%", xlabel="Frequency (Hz)", ylim=(0,104))
    ax.set_xticks(range(len(BINS)), ["DC","1","19","64"])
    ax.axhline(95,color="#777",ls=":",lw=1)
    ax.legend(loc="lower right",frameon=True,fontsize=8)
    fig.text(.065,.04,"Bars on each estimate show a 95% Wilson interval for Monte Carlo coverage.   Dotted line: nominal 95%.")
    fig.savefig(out/"coverage.png",dpi=140,facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("run"))
    parser.add_argument("--seed",type=int,default=24681)
    parser.add_argument("--trials",type=int,default=4096)
    parser.add_argument("--all-estimates",action="store_true",help="also save every trial and design as a compressed NPZ")
    ns = parser.parse_args()
    if ns.seed < 0 or ns.trials < 2:
        parser.error("seed must be nonnegative and trials must be at least 2")
    if ns.out.exists() or ns.out.is_symlink():
        parser.error(f"output path already exists: {ns.out}. Choose a new directory.")
    ns.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".welch-", dir=ns.out.parent) as temporary:
        staging = Path(temporary)
        values = measurements(ns.trials, ns.seed)
        rows = summarize(values)
        result = write_results(staging, rows, values, ns.seed, ns.trials, ns.all_estimates)
        tail_audit(staging, values)
        make_figure(staging, rows)
        try:
            staging.rename(ns.out)
        except OSError as error:
            parser.exit(1, f"could not publish {ns.out}: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
