"""Seeded trials, paired rejection counts and a two-panel research figure."""
import csv
from dataclasses import asdict
import gzip
import io
import json
from math import sqrt
from pathlib import Path
import platform
import numpy as np
import scipy
from spectral import Setup, records, coherence, segment_fft


def interval(count, n):
    z = 1.959963984540054
    p = count / n
    den = 1 + z*z/n
    center = (p + z*z/(2*n))/den
    half = z*sqrt(p*(1-p)/n + z*z/(4*n*n))/den
    return min(p, max(0, center-half)), max(p, min(1, center+half))


def conditions():
    for hop in (64, 32, 16):
        yield f"white-h{hop}", Setup(hop=hop), 0., 0.
    for b in (1, 8):
        yield f"ar98-b{b}", Setup(bin=b), .98, 0.
    for n in (80, 128):
        yield f"short-n{n}", Setup(n=n), 0., 0.
    for c in (.25, .5, .75, .9):
        yield f"shared-{c:g}", Setup(), 0., c


def run_condition(case, writer, trials, seed):
    name, s, phi, coupling = case
    rng = np.random.default_rng(np.random.SeedSequence([seed, s.n]))
    keff, raw, corrected = s.thresholds()
    m_all = []
    chunk = max(1, min(128, 1_000_000 // (2*s.k*s.length)))
    for start in range(0, trials, chunk):
        size = min(chunk, trials - start)
        z = segment_fft(records(rng, size, s.n, phi, coupling), s)
        vals = coherence(z[..., s.bin:s.bin+1])[..., 0]
        if not np.isfinite(vals).all():
            raise ValueError("generated records contain a zero-energy frequency bin")
        for j, val in enumerate(vals):
            writer.writerow((name, start+j, repr(float(val)), int(val > raw), int(val > corrected)))
        m_all.extend(vals)
    values = np.asarray(m_all)
    a, b = int((values > raw).sum()), int((values > corrected).sum())
    alo, ahi = interval(a, trials)
    blo, bhi = interval(b, trials)
    dlo, dhi = interval(a-b, trials) if corrected > raw else (0., 0.)
    tag = "power"
    if coupling == 0:
        if bhi < s.alpha-.015 or blo > s.alpha+.015:
            tag = "outside"
        elif blo >= s.alpha-.015 and bhi <= s.alpha+.015:
            tag = "inside"
        else:
            tag = "uncertain"
    return dict(case=name, **asdict(s), phi=phi, coupling=coupling, population_msc=coupling**2,
                k=s.k, k_effective=keff, baseline_threshold=raw, effective_threshold=corrected,
                trials=trials, baseline_count=a, baseline_rate=a/trials, baseline_lo=alo, baseline_hi=ahi,
                effective_count=b, effective_rate=b/trials, effective_lo=blo, effective_hi=bhi,
                baseline_only=a-b, effective_only=0, paired_drop=(a-b)/trials,
                paired_lo=dlo, paired_hi=dhi, empirical_quantile=float(np.quantile(values, 1-s.alpha)),
                calibration=tag)


def experiment(out, cases, trials, seed):
    if trials < 1 or seed < 0:
        raise ValueError("trials must be positive and seed nonnegative")
    if out.exists():
        raise ValueError(f"choose a new output directory: {out}")
    out.mkdir(parents=True)
    with (out/"trials.csv.gz").open("xb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as gz, io.TextIOWrapper(gz, encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("case","trial","msc","reject_K","reject_effective"))
        rows = [run_condition(case, writer, trials, seed) for case in cases]
    with (out/"summary.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    meta = dict(seed=seed, generator="PCG64: SeedSequence([seed,n])", python=platform.python_version(),
                numpy=np.__version__, scipy=scipy.__version__, detrend=False, periodic_window=True,
                trial_unit="one independent bivariate record at one preselected bin")
    (out/"protocol.json").write_text(json.dumps(meta, indent=2)+"\n")
    return rows


def figure(rows, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    fig, axes = plt.subplots(1, 2, figsize=(10,4.2), gridspec_kw={"width_ratios":[1.35,1]}, layout="constrained")
    left, right = axes
    null = [r for r in rows if not r["coupling"]]
    labels = ["White · 0%", "White · 50%", "White · 75%", "AR(.98) · bin 1", "AR(.98) · bin 8", "Short · N=80", "Short · N=128"]
    power = [rows[2]] + [r for r in rows if r["coupling"]]
    left.axvspan(.035,.065,color="#d9ede8")
    left.axvline(.05, color="#2a685d", lw=1, ls=":")
    for key,label,color,marker,offset in [("baseline","Actual K","#aa4a31","o",-.13),("effective","Effective K","#244d82","s",.13)]:
        def errs(rs):
            return [[r[key+"_rate"]-r[key+"_lo"] for r in rs], [r[key+"_hi"]-r[key+"_rate"] for r in rs]]
        left.errorbar([r[key+"_rate"] for r in null], np.arange(len(null))+offset,
                      xerr=errs(null), fmt=marker, color=color, capsize=2, ms=5, label=label)
        right.errorbar([r["population_msc"] for r in power], [r[key+"_rate"] for r in power],
                       yerr=errs(power), fmt=marker+"-", color=color, capsize=2, ms=5)
    left.set_yticks(np.arange(len(null)), labels)
    left.invert_yaxis()
    left.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    right.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    left.set(xlabel="False positive rate", title="One preselected frequency")
    right.set(xlabel="Population magnitude-squared coherence", ylabel="Rejection probability", ylim=(0,1.04), title="Shared white-noise component")
    for ax in axes:
        ax.spines[["top","right"]].set_visible(False)
    left.legend(loc="lower right", frameon=False)
    fig.suptitle("Welch coherence  /  Window overlap and calibration", fontsize=15)
    fig.savefig(filename, dpi=150)
    plt.close(fig)
