"""Run the fixed protocol, export raw measurements and independent controls."""
import csv
import gzip
import io
import json
from pathlib import Path
import platform

import numpy as np

from receiver import CHANNELS, HOLDOUT, Transmission, qpsk, taps_json

N = 32
CPS = (0, 2, 4, 8)
OFFSETS = range(-10, 7)
CFOS = (0.0, 0.05, 0.25)
SEEDS = (7, 19, 73, 101)
TOL = 1e-10


def summarize(rows):
    names = ("evm_raw", "evm_timing", "evm_timing_center", "evm_oracle", "boundary_residual")
    groups = {}
    for row in rows:
        key = (row["channel"], row["cp"], row["offset"], row["cfo"])
        groups.setdefault(key, []).append(row)
    result = []
    for key, group in groups.items():
        record = dict(zip(("channel", "cp", "offset", "cfo"), key))
        record["seed_count"] = len(group)
        for name in names:
            values = [row[name] for row in group]
            for label, stat in (("min", min), ("median", np.median), ("max", max)):
                record[f"{name}_{label}"] = float(stat(values))
        result.append(record)
    return result


def save_table(path, rows):
    # Numeric data and header are deterministic; gzip has no clock or file name.
    if path.suffix == ".gz":
        sink = io.BytesIO()
        stream = io.TextIOWrapper(sink, encoding="utf-8", newline="")
    else:
        stream = path.open("w", encoding="utf-8", newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    stream.flush()
    if path.suffix == ".gz":
        with path.open("wb") as output, gzip.GzipFile(filename="", fileobj=output, mode="wb", mtime=0) as gz:
            gz.write(sink.getvalue())
    stream.close()


def operator_gap(n, cp, taps, offset):
    """Max entry of linear-map difference on three independent time-domain blocks."""
    identities = np.eye(3*n).reshape(3, n, 3*n)
    sent = np.concatenate((identities[:, n-cp:], identities), axis=1).reshape(-1, 3*n)
    window = np.arange(n) + n+2*cp+offset
    actual = sum(g*sent[window-d] for d, g in taps)
    periodic = sum(g*identities[1, (np.arange(n)+offset-d) % n] for d, g in taps)
    return float(np.max(np.abs(actual-periodic)))


def diagnostic_controls():
    checks = []
    # One row per possible timing offset for every preregistered channel and CP.
    gaps = []
    for name,taps in CHANNELS.items():
        delays = [d for d, _ in taps]
        for cp in CPS:
            for offset in OFFSETS:
                safe = max(delays)-cp <= offset <= min(delays)
                gap = operator_gap(N, cp, taps, offset)
                gaps.append(dict(channel=name, cp=cp, offset=offset, safe=safe, max_entry_gap=gap))
    checks.append(dict(control="full_basis_geometry", cases=len(gaps),
                       mismatches=sum((r["max_entry_gap"] < TOL) != r["safe"] for r in gaps)))

    # Independent single-carrier identity checks measure only the observed frequency bins.
    single = np.zeros((3, N), dtype=complex)
    single[:, 3] = np.exp(1j*np.array([0.1, 1.3, -0.4]))
    tx = Transmission(single, 8, CHANNELS["flat"])
    tones = []
    for cfo in CFOS[1:]:
        observed = tx.observe(0, cfo).observed
        power = abs(observed)**2
        leakage = (power.sum()-power[3])/power.sum()
        exact = 1-(np.sin(np.pi*cfo)/(N*np.sin(np.pi*cfo/N)))**2
        tones.append(dict(cfo=cfo, observed=float(leakage), analytic=float(exact),
                          abs_error=float(abs(leakage-exact))))
    checks.append(dict(control="single_tone_dirichlet", max_error=max(t["abs_error"] for t in tones)))
    single[:] = 0
    single[:, 0] = 1
    constant = Transmission(single, 8, CHANNELS["strong"])
    outer = [constant.observe(offset, 0).metrics["boundary_residual"]
             for offset in OFFSETS if not constant.safe[0] <= offset <= constant.safe[1]]
    checks.append(dict(control="identical_dc_outside", count=len(outer), max_error=max(outer)))

    data = qpsk(N, 997)
    delayed = Transmission(data, 0, CHANNELS["delay"])
    exact = float(np.max(abs(delayed.observe(4, 0).observed-data[1])))
    checks.append(dict(control="pure_delay_signed_phase", max_error=exact))
    held = Transmission(data, 7, HOLDOUT)
    holdout = [held.observe(i, 0).metrics for i in range(-3, 4)]
    checks.append(dict(control="complex_holdout", safe=held.safe,
                       max_inside=max(r["evm_timing"] for r in holdout if r["safe_nominal"]),
                       min_outside=min(r["evm_timing"] for r in holdout if not r["safe_nominal"])))
    passed = (checks[0]["mismatches"] == 0 and checks[1]["max_error"] < TOL and
              checks[2]["max_error"] < TOL and exact < TOL and
              checks[4]["max_inside"] < TOL < checks[4]["min_outside"])
    return dict(checks=checks, tones=tones, controls_passed=passed), gaps, holdout


def draw_chart(path, grouped):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = ("#005a73", "#d37413", "#973d53")
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.2), gridspec_kw={"width_ratios":[1.2, 1]})
    fig.subplots_adjust(left=.085, right=.977, top=.79, bottom=.21, wspace=.31)
    fig.text(.085, .925, "Where an OFDM window stays orthogonal", fontsize=21, weight="bold")
    fig.text(.085, .864, "32 subcarriers  /  8-sample prefix  /  four seeded QPSK streams", fontsize=11)
    for ax in axes:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y", color="#d4dade", lw=.6)
        ax.set_axisbelow(True)
    ax = axes[0]
    ax.set_title("Window position and frequency error", loc="left", fontsize=12, weight="bold")
    ax.axvspan(-4, 0, color="#d5e8dd", alpha=.85)
    def decibels(value):
        return 20*np.log10(np.maximum(1e-5, value))
    for cfo,color,mark in zip(CFOS,colors,("o","s","^")):
        section = [r for r in grouped if r["channel"]=="strong" and r["cp"]==8 and r["cfo"]==cfo]
        ax.plot([r["offset"] for r in section], [decibels(r["evm_timing_center_median"]) for r in section],
                marker=mark, ms=3, color=color, label=f"CFO {cfo:g}")
    ax.set(xlabel="FFT start relative to nominal (samples)", ylabel="Corrected EVM, median (dB)",
           xticks=range(-10,7,2), ylim=(-106,12))
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    ax.text(-2,-73,"safe\nstarts",ha="center",color="#33684a",fontsize=10)
    ax = axes[1]
    ax.set_title("One sample before the safe interval", loc="left", fontsize=12, weight="bold")
    names=("weak","strong","deep")
    for ykey,label,color,mark in (("boundary_residual","Pre-equalizer residual",colors[0],"o"),
                                 ("evm_timing","Equalized EVM",colors[2],"s")):
        med, low, high = [], [], []
        for name in names:
            r=next(r for r in grouped if r["channel"]==name and r["cp"]==8 and r["offset"]==-5 and r["cfo"]==0)
            med.append(decibels(r[ykey+"_median"]))
            low.append(decibels(r[ykey+"_min"]))
            high.append(decibels(r[ykey+"_max"]))
        ax.errorbar(range(3), med, yerr=[np.subtract(med,low),np.subtract(high,med)],
                    capsize=4, color=color, marker=mark, label=label)
    ax.set(xlabel="Delayed-tap amplitude (direct tap = 1)", ylabel="Normalized error (dB)",
           xticks=range(3), xticklabels=("0.20","0.75","0.99"), xlim=(-.3,2.3))
    ax.legend(loc="upper left", fontsize=8, frameon=False)
    fig.text(.085,.075,"Left: timing slope and known midpoint phase removed.  Right: zero CFO; whiskers span four seeds.",
             fontsize=9)
    fig.text(.085,.034,"Shading marks starts free of adjacent-symbol input. Display floor is −100 dB; CSV retains numerical precision.",
             fontsize=9, color="#42515c")
    fig.savefig(path, dpi=145)
    plt.close(fig)


def run(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in SEEDS:
        symbols = qpsk(N, seed)
        for name,taps in CHANNELS.items():
            for cp in CPS:
                tx = Transmission(symbols, cp, taps)
                for cfo in CFOS:
                    for offset in OFFSETS:
                        obs = tx.observe(offset, cfo)
                        row = dict(n=N, cp=cp, channel=name, taps=taps_json(taps), seed=seed)
                        row.update(obs.metrics)
                        row["per_bin_timing_abs_error"] = json.dumps(obs.bin_errors, separators=(",", ":"))
                        rows.append(row)
    grouped = summarize(rows)
    save_table(folder/"windows.csv.gz", rows)
    save_table(folder/"by_condition.csv.gz", grouped)
    controls, gaps, held = diagnostic_controls()
    save_table(folder/"basis_witness.csv", gaps)
    save_table(folder/"complex_holdout.csv", held)
    inside = [r for r in rows if r["safe_nominal"]]
    zeros = [r for r in rows if not r["cfo"]]
    outside = [r for r in zeros if not r["safe_nominal"]]
    max_safe = max(r["evm_timing"] for r in zeros if r["safe_nominal"])
    max_oracle = max(r["evm_oracle"] for r in inside)
    flat = max(r["evm_timing"] for r in zeros if r["channel"]=="flat" and r["cp"]==0 and r["offset"]==0)
    outside_conditions = {(g["channel"], g["cp"], g["offset"]) for g in gaps if not g["safe"]}
    outer_missing = sum(r["boundary_residual_max"] < TOL for r in grouped
                        if r["cfo"] == 0 and (r["channel"], r["cp"], r["offset"]) in outside_conditions)
    summary = dict(n=N, cp=CPS, cfo=CFOS, offsets=[min(OFFSETS),max(OFFSETS)], seeds=SEEDS,
                   raw_rows=len(rows), seed_groups=len(grouped), zero_cfo_rows=len(zeros),
                   zero_cfo_outside_rows=len(outside), zero_cfo_safe_rows=len(zeros)-len(outside),
                   safe_zero_max_timing_evm=max_safe, safe_all_cfo_max_oracle_evm=max_oracle,
                   flat_no_cp_nominal_max=flat,
                   outside_groups_without_seed_witness=outer_missing,
                   outside_rows_accidentally_clean=sum(r["boundary_residual"] < TOL for r in outside),
                   python=platform.python_version(), numpy=np.__version__,
                   tolerance=TOL, **controls)
    summary["passed"] = bool(controls["controls_passed"] and max_safe < TOL and max_oracle < TOL
                             and flat < TOL and outer_missing == 0 and len(rows)==4896)
    (folder/"summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n",encoding="utf-8")
    draw_chart(folder/"window-response.png", grouped)
    print(json.dumps(summary, indent=2))
    if not summary["passed"]:
        raise ValueError("one or more preregistered controls failed; inspect the exported evidence")
