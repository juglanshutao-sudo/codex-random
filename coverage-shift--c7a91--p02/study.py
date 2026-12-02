"""Reproducible blocked Monte Carlo study of transportable prediction intervals."""
import argparse
import csv
import hashlib
import json
import os
import tempfile
from pathlib import Path
from statistics import NormalDist

import numpy as np
from scipy.special import erf
from conformal import ordinary, radii, split_rank

PROTOCOL = Path(__file__).with_name("protocol.json")
SEED = 71439
BOOT_SEED = 91439
REFERENCE_SEED = 115621
SHIFTS = (0.0, 0.5, 1.0, 1.5)
LEVEL = 0.90
QUARTILES = [NormalDist().inv_cdf(q) for q in (0.25, 0.50, 0.75)]
THRESHOLDS = {"gain": 0.05, "coverage": 0.89, "finite": 0.99}


def simulate(seed, block, n_cal, n_target, shift, *, include_reference=False):
    # Independent named streams keep a chosen replicate replayable on its own.
    c_x, c_z, t_x, t_z = [np.random.default_rng(s) for s in
                          np.random.SeedSequence([seed, block]).spawn(4)]
    x = c_x.normal(size=n_cal)
    z = c_z.normal(size=n_cal)
    xt = t_x.normal(size=n_target) + shift
    zt = t_z.normal(size=n_target)
    scale = np.exp(0.65 * xt)
    score = np.exp(0.65 * x) * np.abs(z)
    truth = xt + scale * zt
    residual = scale * np.abs(zt)
    weights = np.exp(shift * x - shift**2 / 2)
    test_weights = np.exp(shift * xt - shift**2 / 2)
    plain = np.broadcast_to(ordinary(score, LEVEL), xt.shape)
    weighted = radii(score, weights, test_weights, LEVEL)
    if shift == 0 and not np.array_equal(plain, weighted):
        raise ArithmeticError("no-shift control disagrees")
    groups = np.searchsorted(np.asarray(QUARTILES) + shift, xt)
    ess = float(weights.sum() ** 2 / (weights @ weights))
    samples = {
        "x": xt, "y": truth, "residual": residual, "w_target": test_weights,
        "quartile": groups + 1, "plain_radius": plain, "weighted_radius": weighted,
    }
    record = {"shift": shift, "block": block, "targets": n_target, "ess": ess}
    methods = {"plain": plain, "weighted": weighted}
    if include_reference:
        normalized_score = score / np.exp(0.65 * x)
        methods["normalized"] = scale * ordinary(normalized_score, LEVEL)
        samples["normalized_radius"] = methods["normalized"]
    for name, radius in methods.items():
        hits = residual <= radius
        finite = np.isfinite(radius)
        # Exact reference conditional on this X and calibrated radius.
        prob = erf(radius / (np.sqrt(2) * scale))
        record.update({
            f"{name}_covered": int(hits.sum()),
            f"{name}_finite": int(finite.sum()),
            f"{name}_expected_covered": float(prob.sum()),
            f"{name}_median_finite_width": float(np.median(2 * radius[finite])) if finite.any() else None,
        })
        for q in range(4):
            mask = groups == q
            record[f"q{q+1}_n"] = int(mask.sum())
            record[f"q{q+1}_{name}_hit"] = int(hits[mask].sum())
    return record, samples


def pooled_median(values):
    finite_values = np.concatenate(values)
    return float(np.median(finite_values)) if finite_values.size else None


def summarize(rows, widths):
    targets = sum(row["targets"] for row in rows)
    result = {"shift": rows[0]["shift"], "blocks": len(rows), "targets": targets,
              "median_ess": float(np.median([r["ess"] for r in rows]))}
    for method in widths:
        result[method] = {"coverage": sum(r[f"{method}_covered"] for r in rows) / targets,
                          "finite": sum(r[f"{method}_finite"] for r in rows) / targets,
                          "conditional_law_coverage": sum(r[f"{method}_expected_covered"] for r in rows) / targets,
                          "median_finite_width": pooled_median(widths[method]),
                          "quartiles": []}
        for q in range(1, 5):
            count = sum(r[f"q{q}_n"] for r in rows)
            hits = sum(r[f"q{q}_{method}_hit"] for r in rows)
            result[method]["quartiles"].append(hits / count if count else None)
    return result


def decision(records, draws, bootstrap_seed):
    """Percentile block bootstrap, pairing all three estimands within a block."""
    obs = np.array([[(r["weighted_covered"] - r["plain_covered"]) / r["targets"],
                     r["weighted_covered"] / r["targets"], r["weighted_finite"] / r["targets"]]
                    for r in records])
    rng = np.random.default_rng(bootstrap_seed)
    estimates = []
    for start in range(0, draws, 64):
        index = rng.integers(0, len(obs), (min(64, draws-start), len(obs)))
        estimates.append(obs[index].mean(axis=1))
    tail = 0.05 / 3
    lower, upper = np.quantile(np.concatenate(estimates), [tail, 1-tail], axis=0)
    metrics = {}
    for j, (key, threshold) in enumerate(THRESHOLDS.items()):
        status = "supported" if lower[j] > threshold else "inconclusive"
        if upper[j] < threshold:
            status = "contradicted"
        metrics[key] = {"estimate": float(obs[:, j].mean()), "lower": float(lower[j]),
                        "upper": float(upper[j]), "threshold": threshold, "status": status}
    statuses = [m["status"] for m in metrics.values()]
    overall = "supported" if all(s == "supported" for s in statuses) else "inconclusive"
    if "contradicted" in statuses:
        overall = "contradicted"
    return {"classification": overall, "metrics": metrics,
            "one_sided_tail_probability": tail, "bootstrap_draws": draws}


def subgroup_gain(rows, draws, seed):
    """Descriptive paired percentile interval for a difference of pooled Q4 rates."""
    counts = np.array([[r["q4_normalized_hit"] - r["q4_weighted_hit"], r["q4_n"]] for r in rows])
    rng = np.random.default_rng(seed)
    estimates = []
    for start in range(0, draws, 64):
        idx = rng.integers(0, len(counts), (min(64, draws-start), len(counts)))
        sums = counts[idx].sum(axis=1)
        valid = sums[:, 1] > 0
        estimates.extend(sums[valid, 0] / sums[valid, 1])
    if not estimates:
        return None
    low, high = np.quantile(estimates, [.025, .975])
    totals = counts.sum(axis=0)
    return {"estimate": float(totals[0]/totals[1]), "lower": float(low), "upper": float(high),
            "usable_draws": len(estimates)}


def write_figure(results, output):
    # An isolated cache avoids requiring a writable home or a graphical desktop.
    with tempfile.TemporaryDirectory() as cache:
        os.environ.setdefault("MPLCONFIGDIR", cache)
        os.environ.setdefault("XDG_CACHE_HOME", cache)
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(1, 2, figsize=(9.8, 4.5), layout="constrained")
        styles = [("plain", "#36758a"), ("weighted", "#b74b1b")]
        if "normalized" in results[0]:
            styles.append(("normalized", "#6652a5"))
        shifts = [s["shift"] for s in results]
        ax = axes[0]
        for method, color in styles:
            ax.plot(shifts, [s[method]["coverage"] for s in results],
                    color=color, marker="o", lw=2, label=method.capitalize())
        ax.set(xlabel="Target mean shift (standard deviations)", ylabel="Target coverage",
               title="Marginal coverage under shift", ylim=(0, 1.025))
        ax.legend(frameon=False, loc="lower left")
        ax = axes[1]
        scenario = next((s for s in results if s["shift"] == 1), results[0])
        for method, color in styles:
            ax.plot(range(1, 5), scenario[method]["quartiles"], color=color, marker="o", lw=2)
        ax.set(xlabel="Population quartile of target X", title=f"Within target quartiles (shift {scenario['shift']:g})",
               xticks=range(1, 5), ylabel="Target coverage", ylim=(0, 1.025))
        for ax in axes:
            ax.axhline(LEVEL, color="#596275", ls="--", lw=1)
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", color="#e6e8ec")
            ax.set_axisbelow(True)
        fig.savefig(output, dpi=150)
        plt.close(fig)


def replay(args, destination):
    row, samples = simulate(args.seed, args.block, args.n_cal, args.n_target, args.shift,
                            include_reference=args.include_reference)
    with (destination / "targets.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(samples)
        writer.writerows(zip(*samples.values()))
    return {"config": vars_config(args), "block_counts": row}


def vars_config(args):
    config = vars(args).copy()
    del config["out"]
    if config.get("include_reference") is False:
        del config["include_reference"]
    return config


def run(args, destination):
    results, primary = [], None
    reference = args.command == "reference"
    with (destination / "blocks.csv").open("w", newline="") as stream:
        writer = None
        for shift in sorted(args.shifts):
            rows = []
            widths = {"plain": [], "weighted": []}
            if reference:
                widths["normalized"] = []
            for block in range(args.blocks):
                row, samples = simulate(args.seed, block, args.n_cal, args.n_target, shift,
                                        include_reference=reference)
                rows.append(row)
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                for method in widths:
                    radius = samples[f"{method}_radius"]
                    widths[method].append(2 * radius[np.isfinite(radius)])
            results.append(summarize(rows, widths))
            if reference:
                results[-1]["q4_gain_normalized_vs_weighted"] = subgroup_gain(rows, args.bootstrap, args.bootstrap_seed)
            elif shift == 1:
                primary = decision(rows, args.bootstrap, args.bootstrap_seed)
    registered = (args.seed, args.blocks, args.n_cal, args.n_target, args.bootstrap,
                  tuple(sorted(args.shifts)), args.bootstrap_seed) == (SEED, 400, 256, 512, 5000, SHIFTS, BOOT_SEED)
    write_figure(results, destination / "coverage.png")
    if reference:
        rank = split_rank(args.n_cal, LEVEL)
        return {"mode": "exploratory-normalized-score", "config": vars_config(args),
                "expected_normalized_coverage": min(rank / (args.n_cal + 1), 1.0),
                "reference_design_sha256": hashlib.sha256(
                    PROTOCOL.with_name("evidence").joinpath("reference-design.json").read_bytes()).hexdigest(),
                "results": results}
    return {"mode": "preregistered" if registered else "exploratory", "config": vars_config(args),
            "protocol_sha256": hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
            "results": results, "at_shift_one": primary}


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def nonnegative(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("must be nonnegative")
    return number


def shift_value(value):
    shift = float(value)
    if not np.isfinite(shift) or abs(shift) > 6:
        raise argparse.ArgumentTypeError("shift must be finite and between -6 and 6")
    return shift


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    study = commands.add_parser("run", help="run paired simulations and produce report files")
    reference = commands.add_parser("reference", help="compare the known-scale normalized score with both baselines")
    trial = commands.add_parser("replay", help="rebuild a single cluster and save all target predictions")
    for command in (study, trial, reference):
        command.add_argument("--out", required=True, type=Path, help="new output directory")
        command.add_argument("--seed", type=nonnegative, default=SEED)
        command.add_argument("--n-cal", type=positive, default=256)
        command.add_argument("--n-target", type=positive, default=512)
    reference.set_defaults(seed=REFERENCE_SEED)
    for comparison in (study, reference):
        comparison.add_argument("--blocks", type=positive, default=400)
        comparison.add_argument("--bootstrap", type=positive, default=5000)
        comparison.add_argument("--bootstrap-seed", type=nonnegative, default=BOOT_SEED)
        comparison.add_argument("--shifts", type=shift_value, nargs="+", default=list(SHIFTS))
    trial.add_argument("--block", type=nonnegative, default=0)
    trial.add_argument("--shift", type=shift_value, default=1.0)
    trial.add_argument("--include-reference", action="store_true", help="also export normalized radii")
    args = parser.parse_args()
    if args.command in ("run", "reference") and (args.blocks < 2 or args.bootstrap < 2 or len(set(args.shifts)) != len(args.shifts)):
        parser.error("use distinct shifts, at least two blocks, and at least two bootstrap draws")
    if args.out.exists():
        parser.error("output already exists; choose a new directory")
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".study-", dir=args.out.parent) as root:
            directory = Path(root) / "result"
            directory.mkdir()
            result = replay(args, directory) if args.command == "replay" else run(args, directory)
            (directory / "report.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
            directory.rename(args.out)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"study failed: {exc}\n")
    print(f"Saved {args.out}/report.json")


if __name__ == "__main__":
    main()
