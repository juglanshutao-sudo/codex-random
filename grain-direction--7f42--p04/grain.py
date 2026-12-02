#!/usr/bin/env python3
"""Run the paired experiment or render an individual stripe texture."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from core import METHODS, estimate, integral, samplers, square_side

DEFAULT = Path(__file__).with_name("protocol.json")
COLORS = dict(zip(METHODS, ["#7b8590", "#087d78", "#b54523", "#4755a0"]))
RAW = ["split", "budget", "frequency", "trial", "width_deg", "fine_axis", "local_deg", "world_deg",
       "phase1_rad", "phase3_rad", "truth", *METHODS]


def validate(config):
    for key in ("design_frequencies", "holdout_frequencies", "widths_deg", "budgets"):
        values = config[key]
        if not values or len(values) != len(set(values)) or not all(math.isfinite(v) for v in values):
            raise ValueError(f"{key} must have distinct finite values")
    for n in config["budgets"]:
        square_side(n)
    if config["trials"] < 2 or config["bootstrap"] < 199:
        raise ValueError("need at least 2 trials and 199 bootstrap resamples")
    widths = config["widths_deg"]
    if widths != sorted(widths) or min(widths) < 0 or max(widths) > 90:
        raise ValueError("widths must increase within [0,90]")
    for split in ("design", "holdout"):
        if min(config[f"{split}_frequencies"]) < 0:
            raise ValueError("frequency in cycles per pixel must be nonnegative")
        h = config[f"{split}_harmonics"]
        if [order for order, _ in h] not in ([1], [1, 3]):
            raise ValueError("supported harmonic orders are [1] or [1,3]")
        if not all(math.isfinite(a) for _, a in h) or sum(abs(a) for _, a in h) > 0.5:
            raise ValueError("total absolute amplitude must be finite and at most 0.5")


def output_table(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def simulate(config, split, split_id, n, writer):
    trials, widths = config["trials"], config["widths_deg"]
    frequencies, harmonics = config[f"{split}_frequencies"], config[f"{split}_harmonics"]
    errors = np.empty((len(frequencies), trials, len(widths), len(METHODS)))
    for fi, f in enumerate(frequencies):
        src, patterns = np.random.SeedSequence([config["seed"], split_id, n, fi]).spawn(2)
        rng = np.random.default_rng(src)
        phases = rng.uniform(-np.pi, np.pi, (trials, len(harmonics)))
        signed = rng.uniform(-1, 1, trials)
        swapped = rng.integers(2, size=trials).astype(bool)
        points = samplers(patterns, trials, n)
        for wi, width in enumerate(widths):
            local_deg = signed * width
            angle = np.radians(local_deg)
            truth = integral(f, angle, phases, harmonics)
            estimates = np.stack([estimate(points[m], f, angle, phases, harmonics) for m in METHODS], axis=1)
            errors[fi, :, wi] = (estimates - truth[:, None]) ** 2
            for t in range(trials):
                # Swapping both world axes preserves the centered square's box integral.
                world_deg = 90 - local_deg[t] if swapped[t] else local_deg[t]
                writer.writerow([split, n, f, t, width, "y" if swapped[t] else "x",
                                 local_deg[t], world_deg, phases[t, 0],
                                 phases[t, 1] if len(harmonics) > 1 else "", truth[t], *estimates[t]])
    return errors


def simultaneous_band(pairs, count, rng):
    """Studentize paired mean contrasts, then take a max over the width family."""
    nf, nt, nw = pairs.shape
    center = pairs.mean(axis=(0, 1))
    scale = np.sqrt(pairs.var(axis=1, ddof=1).sum(axis=0) / nt) / nf
    boot = np.zeros((count, nw))
    for stratum in pairs:
        weights = rng.multinomial(nt, np.full(nt, 1 / nt), size=count)
        boot += np.einsum("bt,tw->bw", weights, stratum) / (nt * nf)
    standardized = np.divide(boot - center, scale, out=np.zeros_like(boot), where=scale > 0)
    critical = np.quantile(abs(standardized).max(axis=1), 0.95)
    return center, center - critical * scale, center + critical * scale


def brackets(widths, lo, hi):
    last = None
    found = []
    for width, left, right in zip(widths, lo, hi):
        sign = "rectangle" if right < 0 else "square" if left > 0 else None
        if sign is None:
            continue
        if last and sign != last[1]:
            found.append({"from_deg": last[0], "to_deg": width, "first_favored": last[1], "then_favored": sign})
        last = (width, sign)
    return found


def plot_curves(results, widths, budgets, dest):
    fig, axes = plt.subplots(2, len(budgets), figsize=(4.6 * len(budgets), 6.2), squeeze=False, sharex=True)
    for col, n in enumerate(budgets):
        errors, (delta, lo, hi) = results[n]
        upper, lower = axes[:, col]
        for method, curve in zip(METHODS, errors.T):
            upper.plot(widths, curve, ".-", color=COLORS[method], label=method)
        if np.all(errors > 0):
            upper.set_yscale("log")
        upper.set_title(f"{n} samples per pixel", loc="left", fontweight="bold")
        upper.set_ylabel("Mean squared error")
        lower.axhline(0, color="#7b8590", linewidth=0.9)
        lower.fill_between(widths, lo, hi, color="#e8cab9")
        lower.plot(widths, delta, "o-", color=COLORS["rectangle"], markersize=3)
        lower.set_xlabel("Direction error half-width (degrees)")
        lower.set_ylabel("MSE(rectangle) − MSE(square)")
        lower.ticklabel_format(style="sci", axis="y", scilimits=(0, 0))
        for ax in (upper, lower):
            ax.grid(axis="y", alpha=0.2)
            ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle(f"{dest.stem.capitalize()}   /   Directional sampling", x=0.08, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(dest, dpi=155)
    plt.close(fig)


def experiment(config, out):
    validate(config)
    out.mkdir(parents=True, exist_ok=True)
    (out / "protocol.json").write_text(json.dumps(config, indent=2) + "\n")
    metrics, contrasts, cross = [], [], []
    widths = config["widths_deg"]
    with (out / "trials.csv.gz").open("wb") as file:
        with gzip.GzipFile(fileobj=file, mode="wb", filename="", mtime=0, compresslevel=6) as archive:
            with io.TextIOWrapper(archive, newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(RAW)
                for split_id, split in enumerate(("design", "holdout")):
                    plotted = {}
                    for n in config["budgets"]:
                        errors = simulate(config, split, split_id, n, writer)
                        rng = np.random.default_rng([config["seed"], 41, split_id, n])
                        band = simultaneous_band(errors[..., 2] - errors[..., 1], config["bootstrap"], rng)
                        plotted[n] = errors.mean(axis=(0, 1)), band
                        frequencies = config[f"{split}_frequencies"]
                        for f, part in [("all", errors.reshape(-1, len(widths), len(METHODS))), *zip(frequencies, errors)]:
                            means, tails = part.mean(axis=0), np.quantile(part, 0.9, axis=0)
                            for wi, width in enumerate(widths):
                                for mi, method in enumerate(METHODS):
                                    metrics.append(dict(split=split, budget=n, frequency=f, width_deg=width,
                                                        method=method, mse=means[wi, mi], p90_sq_error=tails[wi, mi],
                                                        textures=len(part)))
                        for w, d, l, h in zip(widths, *band):
                            contrasts.append(dict(split=split, budget=n, width_deg=w, delta_mse=d, lower95=l, upper95=h))
                        cross.append(dict(split=split, budget=n, brackets=brackets(widths, *band[1:])))
                    plot_curves(plotted, widths, config["budgets"], out / f"{split}.png")
    output_table(out / "metrics.csv", metrics)
    output_table(out / "contrasts.csv", contrasts)
    (out / "brackets.json").write_text(json.dumps(cross, indent=2) + "\n")
    print(json.dumps(cross, indent=2))


def render(args):
    if not (math.isfinite(args.frequency) and args.frequency >= 0 and math.isfinite(args.angle)):
        raise ValueError("frequency must be nonnegative and angle finite")
    if not 8 <= args.size <= 256:
        raise ValueError("render size must lie between 8 and 256")
    square_side(args.budget)
    args.out.mkdir(parents=True, exist_ok=True)
    angle = np.radians(args.angle)
    coords = np.arange(args.size) - (args.size - 1) / 2
    x, y = np.meshgrid(coords, coords)
    phase = (2 * np.pi * args.frequency * (x.ravel() * np.cos(angle) + y.ravel() * np.sin(angle)) + 0.38)[:, None]
    values = {m: [] for m in ("truth", *METHODS)}
    for i in range(0, len(phase), 128):
        subset = phase[i:i + 128]
        directions = np.full(len(subset), angle)
        patterns = samplers(np.random.SeedSequence([args.seed, i]), len(subset), args.budget)
        values["truth"].extend(integral(args.frequency, directions, subset, [(1, 0.5)]))
        for m in METHODS:
            values[m].extend(estimate(patterns[m], args.frequency, directions, subset, [(1, 0.5)]))
    fig, axes = plt.subplots(1, 5, figsize=(11.6, 2.85))
    actual = np.array(values["truth"])
    for ax, (method, v) in zip(axes, values.items()):
        arr = np.array(v).reshape(x.shape)
        np.save(args.out / f"{method}.npy", arr)
        ax.imshow(arr, cmap="gray", vmin=0, vmax=1, interpolation="nearest")
        ax.set_title(method, loc="left", fontweight="bold", fontsize=10)
        ax.axis("off")
        if method != "truth":
            ax.text(0, -0.07, f"MSE {np.mean((v - actual)**2):.3g}", transform=ax.transAxes, fontsize=8)
    fig.suptitle(f"{args.frequency:g} cycles/pixel    ·    {args.angle:g}° to fine axis    ·    {args.budget} samples/pixel",
                 x=0.013, ha="left")
    fig.tight_layout()
    fig.savefig(args.out / "render.png", dpi=150)
    plt.close(fig)
    (args.out / "settings.json").write_text(json.dumps({k:v for k,v in vars(args).items() if k != "out"}, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="paired, frequency-stratified trial sweep")
    run.add_argument("--protocol", type=Path, default=DEFAULT)
    run.add_argument("--out", type=Path, required=True)
    render_cmd = sub.add_parser("render", help="render a stripe and four equal-cost reconstructions")
    for key, dtype, value in [("budget", int, 16), ("angle", float, 18), ("frequency", float, 0.71),
                              ("size", int, 48), ("seed", int, 1205)]:
        render_cmd.add_argument("--" + key, type=dtype, default=value)
    render_cmd.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.cmd == "run":
            experiment(json.loads(args.protocol.read_text()), args.out)
        else:
            render(args)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
