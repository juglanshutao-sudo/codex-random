"""Run an equal-query trace study and export paired evidence."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

import trace_study as study
import numpy as np

ROOT = Path(__file__).resolve().parent
PLAN = json.loads((ROOT / "docs/preregistration.json").read_text())["implementation_freeze"]
DEFAULT_SPIKES = PLAN["spikes"]


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new output directory")
    parser.add_argument("--dim", type=int, default=256)
    parser.add_argument("--rank", type=int, default=4)
    parser.add_argument("--budget", type=int, default=48, help="number of vector columns per method")
    parser.add_argument("--spikes", type=float, nargs="+", default=DEFAULT_SPIKES)
    parser.add_argument("--orientation", choices=["random", "diagonal"], default="random")
    parser.add_argument("--trials", type=int, default=512)
    parser.add_argument("--bootstrap", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=20261202)
    args = parser.parse_args(argv)
    if not 1 <= args.rank <= args.dim:
        parser.error("rank must be in [1, dim]")
    if args.budget < 3 or args.budget % 3 or args.budget // 3 > args.dim:
        parser.error("budget must be a positive multiple of three with budget / 3 <= dim")
    if args.trials < 2 or args.bootstrap < 2 or args.seed < 0:
        parser.error("trials and bootstrap draws must be >= 2; seed must be nonnegative")
    if len(set(args.spikes)) != len(args.spikes) or any(not math.isfinite(s) or s < 0 for s in args.spikes):
        parser.error("spikes must be unique finite nonnegative numbers")
    if args.out.exists():
        parser.error(f"output already exists: {args.out}")
    return args


def registered(args):
    return (args.dim, args.rank, args.budget, args.spikes, args.trials, args.bootstrap,
            args.seed, args.orientation) == (256, 4, 48, DEFAULT_SPIKES, 512, 5000, 20261202, "random")


def ratio_intervals(errors, draws, seed, defined):
    """Resample the same complete replicate rows over all columns and methods."""
    n, levels, _ = errors.shape
    stream = np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, 0xB007])))
    ratios = np.full((draws, levels), np.nan)
    squared = errors ** 2
    for first in range(0, draws, 64):
        size = min(64, draws - first)
        indices = stream.integers(n, size=(size, n))
        means = squared[indices].mean(axis=1)
        valid = (means[:, :, 0] > 0) & defined
        block = np.divide(means[:, :, 1], means[:, :, 0],
                          out=np.full((size, levels), np.nan), where=valid)
        ratios[first:first + size] = np.sqrt(block)
    return ratios


def summarize(args, groups):
    ordered = sorted(groups)
    data = np.array([[[r["hutch_rel"], r["hutchpp_rel"]] for r in groups[s]] for s in ordered])
    errors = data.transpose(1, 0, 2)
    # Rademacher returns the analytic trace on diagonal operators by construction.
    defined = np.array([s > 0 and args.orientation != "diagonal" and args.rank < args.dim
                        and np.any(errors[:, i, 0] != 0) for i, s in enumerate(ordered)])
    ratio_draws = ratio_intervals(errors, args.bootstrap, args.seed, defined)
    summaries = []
    for i, s in enumerate(ordered):
        rows = groups[s]
        rms = np.sqrt(np.mean(errors[:, i] ** 2, axis=0))
        stat = {"spike":s, "trace":rows[0]["truth"], "hutch_rrmse":float(rms[0]),
                "hutchpp_rrmse":float(rms[1]), "ratio":None, "ratio_ci":None,
                "endpoint":"descriptive", "decision":None}
        if defined[i]:
            stat["ratio"] = float(rms[1] / rms[0])
            if np.all(np.isfinite(ratio_draws[:, i])):
                stat["ratio_ci"] = np.quantile(ratio_draws[:, i], [0.0125, 0.9875]).tolist()
        if registered(args) and s in (0.25, 256):
            stat["endpoint"] = "primary"
            if stat["ratio_ci"]:
                lo, hi = stat["ratio_ci"]
                support = lo > 1.25 if s == 0.25 else hi < .75
                ruled_out = hi < 1.25 if s == 0.25 else lo > .75
                stat["decision"] = "supported" if support else "ruled out" if ruled_out else "inconclusive"
            else:
                stat["decision"] = "inconclusive"
        for method in ("hutch", "hutchpp"):
            stat[method + "_mae"] = float(np.mean([r[method + "_abs"] for r in rows]))
            stat[method + "_median_us"] = float(np.median([r[method + "_ns"] for r in rows]) / 1000)
        stat["qr_median_us"] = float(np.median([r["qr_ns"] for r in rows]) / 1000)
        summaries.append(stat)
    return summaries


def chart(summary, args, directory):
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/trace-budget-mpl")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x = np.arange(len(summary))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
    for field, name, color in (("hutch_rrmse","Hutchinson","#216783"),("hutchpp_rrmse","Hutch++","#ac471d")):
        axes[0].plot(x, 100*np.array([v[field] for v in summary]), "o-", color=color, label=name)
    axes[0].set_ylabel("Relative RMSE (%)")
    axes[0].set_yscale("symlog", linthresh=0.01)
    axes[0].legend(frameon=False)
    for i, row in enumerate(summary):
        ci, point = row["ratio_ci"], row["ratio"]
        if ci:
            axes[1].vlines(i, *ci, color="#283e70", lw=2)
        if point is not None:
            axes[1].plot(i, point, "o", color="#283e70")
    axes[1].axhline(1, ls="--", color="#555555", label="Equal RMSE")
    axes[1].set_ylabel("Hutch++ / Hutchinson RMSE")
    axes[1].set_yscale("symlog", linthresh=.1)
    axes[1].legend(frameon=False)
    if all(row["ratio"] is None for row in summary):
        axes[1].text(.5, .7, "Ratio undefined", transform=axes[1].transAxes, ha="center")
    for ax in axes:
        ax.set_xticks(x, [f"{v['spike']:g}" for v in summary])
        ax.set_xlabel("Spike amplitude s")
        ax.grid(axis="y", alpha=.22)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"{args.budget} vector queries per estimator · {args.trials} paired trials · {args.orientation} basis")
    fig.savefig(directory / "crossover.png", dpi=155)
    plt.close(fig)


def write_run(args, directory):
    groups = {s: [] for s in args.spikes}
    for trial in range(args.trials):
        inputs = study.inputs(args.dim, args.rank, args.budget, args.seed, trial, args.orientation)
        for spike in args.spikes:
            groups[spike].append(study.trial_row(trial, *inputs, spike, args.budget))
    rows = [row for group in groups.values() for row in group]
    with (directory / "trials.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)
    summary = summarize(args, groups)
    primary = [r["decision"] for r in summary if r["endpoint"]=="primary"]
    if not primary:
        decision = "descriptive only"
    elif "ruled out" in primary:
        decision = "conjunction ruled out"
    elif all(s == "supported" for s in primary):
        decision = "conjunction supported in registered setting"
    else:
        decision = "conjunction inconclusive"
    metadata = {"study":"trace-spectrum-crossover","protocol":"registered" if registered(args) else "exploratory",
                "decision":decision,"configuration":{k:v for k,v in vars(args).items() if k!="out"},
                "versions":{"python":platform.python_version(),"numpy":np.__version__},
                "blas_build":np.show_config(mode="dicts").get("Build Dependencies",{}).get("blas",{}),
                "single_thread_env":{k:os.environ[k] for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")},
                "interval":"97.5% paired replicate bootstrap percentile; intermediate levels descriptive",
                "results":summary}
    (directory/"summary.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    chart(summary, args, directory)
    return decision


def main():
    args = parse()
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent, prefix=".trace-") as tmp:
            destination = Path(tmp) / "ready"
            destination.mkdir()
            result = write_run(args, destination)
            destination.rename(args.out)
    except (ValueError, OSError, ArithmeticError, MemoryError) as exc:
        sys.exit(f"study failed: {exc}")
    print(f"{result}; {args.trials * len(args.spikes)} paired rows in {args.out}")


if __name__ == "__main__":
    main()
