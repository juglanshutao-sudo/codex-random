"""Reproducible two-mode frequency and damping benchmark."""
import argparse
import csv
import itertools
import json
import os
import platform
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import scipy
from scipy.optimize import least_squares

RATE = 1000
SAMPLES = 96
REPLICATES = 32
BASE_SEED = 418357
METHODS = ("pencil", "hann", "rectangular")
DECAY_BOUNDS = (0, 80)
OUTPUTS = ("cells.csv", "trials.jsonl", "summary.json")
COMPARISON_NAME = "damping-comparison.json"


def signal(time, hz, rates, phases):
    time = np.asarray(time)[:, None]
    return np.sum(np.exp(-time * rates) * np.cos(2 * np.pi * time * hz + phases), axis=1)


def checked_samples(samples, sample_rate, minimum):
    samples = np.asarray(samples)
    if samples.ndim != 1 or len(samples) < minimum or np.iscomplexobj(samples):
        raise ValueError(f"expected at least {minimum} real samples")
    if not np.isfinite(samples).all() or not np.isfinite(sample_rate) or sample_rate <= 0:
        raise ValueError("samples must be finite and sample rate must be positive and finite")
    return samples.astype(float)


def pencil(samples, sample_rate):
    """Return sorted (Hz, rate/s) for the two positive-angle poles."""
    x = checked_samples(samples, sample_rate, 10)
    rank = 4
    blocks = np.lib.stride_tricks.sliding_window_view(x, min(40, len(x) // 2) + 1)
    left, singular, right = np.linalg.svd(blocks[:, :-1], full_matrices=False)
    if singular[rank - 1] <= np.finfo(float).eps * max(blocks.shape) * singular[0]:
        return []
    reduced = (left[:, :rank].T @ blocks[:, 1:] @ right[:rank].T) / singular[:rank]
    poles = np.linalg.eigvals(reduced)
    # Keep growing modes as negative decay estimates so their errors remain measurable.
    poles = poles[poles.imag > 0]
    return sorted(
        (float(np.angle(pole) * sample_rate / (2 * np.pi)),
         float(-np.log(abs(pole)) * sample_rate))
        for pole in poles
    )


def fft_peaks(samples, sample_rate, window="hann"):
    """Return up to two sorted positive-frequency local maxima, in Hz."""
    x = checked_samples(samples, sample_rate, 4)
    if window == "hann":
        x = x * np.hanning(len(x))
    elif window != "rectangular":
        raise ValueError("window must be hann or rectangular")
    transform_size = len(x) * 16
    magnitude = np.abs(np.fft.rfft(x, n=transform_size))
    locations = np.flatnonzero(
        (magnitude[1:-1] > magnitude[:-2]) & (magnitude[1:-1] > magnitude[2:])
    ) + 1
    strongest = sorted(locations, key=lambda index: (-magnitude[index], index))[:2]
    refined = []
    for index in strongest:
        left, center, right = np.log(np.maximum(magnitude[index - 1:index + 2], np.finfo(float).tiny))
        denominator = left - 2 * center + right
        offset = 0.5 * (left - right) / denominator if denominator < 0 else 0
        refined.append(float((index + offset) * sample_rate / transform_size))
    return sorted(refined)


def refine_decay(samples, sample_rate, frequencies, pencil_rates):
    """Fit bounded damping at fixed frequencies with linear quadrature coefficients."""
    x = checked_samples(samples, sample_rate, 10)
    t = np.arange(len(x)) / sample_rate
    angles = 2 * np.pi * t[:, None] * frequencies
    quadratures = np.column_stack((np.cos(angles), np.sin(angles)))

    def residual(rates):
        envelopes = np.exp(-t[:, None] * rates)
        design = quadratures * np.column_stack((envelopes, envelopes))
        coefficients = np.linalg.lstsq(design, x, rcond=None)[0]
        return design @ coefficients - x

    starts = (np.clip(pencil_rates, *DECAY_BOUNDS), np.full(2, 20.0))
    fits = [least_squares(residual, start, bounds=DECAY_BOUNDS, max_nfev=60) for start in starts]
    converged = [fit for fit in fits if fit.success]
    if not converged:
        return {"rates": list(pencil_rates), "converged": False,
                "residual_rms": None}
    best = min(converged, key=lambda fit: fit.cost)
    return {"rates": best.x.tolist(), "converged": True,
            "residual_rms": float(np.linalg.norm(best.fun) / np.sqrt(len(x)))}


def trial(gap, rates, snr, seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    center = rng.uniform(165, 195)
    hz = [center - gap / 2, center + gap / 2]
    phases = rng.uniform(0, 2 * np.pi, size=2)
    clean = signal(np.arange(SAMPLES) / RATE, hz, rates, phases)
    noise = rng.normal(size=SAMPLES)
    noise *= np.linalg.norm(clean) / (np.linalg.norm(noise) * 10 ** (snr / 20))
    noisy = clean + noise
    modes = pencil(noisy, RATE)
    estimates = {
        "pencil": [mode[0] for mode in modes],
        "hann": fft_peaks(noisy, RATE),
        "rectangular": fft_peaks(noisy, RATE, "rectangular"),
    }
    pencil_rates = [mode[1] for mode in modes]
    fitted = refine_decay(noisy, RATE, estimates["pencil"], pencil_rates) if len(modes) == 2 else None
    return {
        "seed": seed, "gap": gap, "rates": list(rates),
        "snr_db": float(20 * np.log10(np.linalg.norm(clean) / np.linalg.norm(noise))),
        "truth_hz": hz, "pencil_rates": pencil_rates, "fitted_decay": fitted,
        "estimates_hz": estimates,
        "within_frequency_tolerance": {
            method: len(estimate) == 2 and all(abs(a - b) <= 2 for a, b in zip(estimate, hz))
            for method, estimate in estimates.items()
        },
    }


def summarize(rows):
    result = {"trials": len(rows)}
    for method in METHODS:
        result[method] = sum(row["within_frequency_tolerance"][method] for row in rows)
    pair = [(row["within_frequency_tolerance"]["pencil"], row["within_frequency_tolerance"]["hann"]) for row in rows]
    result["pencil_only"] = pair.count((True, False))
    result["hann_only"] = pair.count((False, True))
    complete = [row for row in rows if len(row["pencil_rates"]) == 2]
    matched = [row for row in complete if row["within_frequency_tolerance"]["pencil"]]
    result["incomplete_pencil"] = len(rows) - len(complete)
    result["damping"] = {
        "all_two_pencil_modes": damping_errors(complete),
        "both_frequencies_within_tolerance": damping_errors(matched),
    }
    return result


def damping_errors(rows):
    stats = {"trials": len(rows), "mode_estimates": 2 * len(rows),
             "fit_fallbacks": sum(not row["fitted_decay"]["converged"] for row in rows)}
    for method, get_rates in (("pencil", lambda row: row["pencil_rates"]),
                              ("fitted", lambda row: row["fitted_decay"]["rates"])):
        errors = [value - target for row in rows
                  for value, target in zip(get_rates(row), row["rates"])]
        stats[f"{method}_mae_per_s"] = float(np.mean(np.abs(errors))) if errors else None
        stats[f"{method}_largest_signed_error_per_s"] = max(errors, key=abs, default=None)
    return stats


def damping_comparison(rows, base_seed):
    complete = [row for row in rows if len(row["pencil_rates"]) == 2]
    matched = [row for row in complete if row["within_frequency_tolerance"]["pencil"]]

    def paired(group):
        raw = np.asarray([row["pencil_rates"] for row in group], dtype=float).reshape(-1, 2)
        fitted = np.asarray([row["fitted_decay"]["rates"] for row in group], dtype=float).reshape(-1, 2)
        truth = np.asarray([row["rates"] for row in group], dtype=float).reshape(-1, 2)
        raw_errors = np.abs(raw - truth).mean(axis=1)
        clip_errors = np.abs(np.clip(raw, *DECAY_BOUNDS) - truth).mean(axis=1)
        fit_errors = np.abs(fitted - truth).mean(axis=1)
        margin = clip_errors - fit_errors
        return {
            "trials": len(group),
            "mode_estimates": 2 * len(group),
            "fit_fallbacks": sum(not row["fitted_decay"]["converged"] for row in group),
            "raw_mae_per_s": float(raw_errors.mean()) if group else None,
            "clipped_mae_per_s": float(clip_errors.mean()) if group else None,
            "refit_mae_per_s": float(fit_errors.mean()) if group else None,
            "mean_refit_reduction_vs_clipped_per_s": float(margin.mean()) if group else None,
            "refit_win_trials": int(np.count_nonzero(margin > 1e-9)),
            "refit_tie_trials": int(np.count_nonzero(np.abs(margin) <= 1e-9)),
            "refit_loss_trials": int(np.count_nonzero(margin < -1e-9)),
        }

    return {
        "base_seed": base_seed,
        "last_seed": base_seed + REPLICATES - 1,
        "total_trials": len(rows),
        "decay_bounds_per_s": DECAY_BOUNDS,
        "all_two_pencil_modes": paired(complete),
        "both_frequencies_within_tolerance": paired(matched),
    }


def ensure_outputs_available(destination, names):
    for name in names:
        target = destination / name
        # lexists also detects links whose targets do not exist.
        if os.path.lexists(target):
            raise FileExistsError(f"output already exists: {target}")


def publish_outputs(staging, destination, names):
    """Install staged files exclusively, and undo this writer's links on failure."""
    linked = []
    succeeded = False
    try:
        for name in names:
            source = staging / name
            target = destination / name
            stat = source.stat()
            linked.append((target, stat.st_dev, stat.st_ino))
            os.link(source, target)
        succeeded = True
    finally:
        if not succeeded:
            for target, device, inode in reversed(linked):
                try:
                    current = target.lstat()
                    if (current.st_dev, current.st_ino) == (device, inode):
                        target.unlink()
                except FileNotFoundError:
                    pass


def run(destination, *, base_seed=BASE_SEED, compare_damping=False):
    if base_seed < 0:
        raise ValueError("base seed must be nonnegative")
    names = (*OUTPUTS[:-1], COMPARISON_NAME, OUTPUTS[-1]) if compare_damping else OUTPUTS
    ensure_outputs_available(destination, names)
    rows = []
    cells = []
    configurations = itertools.product([5, 9, 15, 26], [(7, 11), (22, 33)], [10, 20, 35])
    for cell, (gap, rates, snr) in enumerate(configurations):
        group = [trial(gap, rates, snr, base_seed + i) for i in range(REPLICATES)]
        for index, row in enumerate(group):
            row.update(cell=cell, replicate=index, target_snr_db=snr)
        summary = summarize(group)
        damping = summary.pop("damping")
        flat_damping = {f"{subset}_{metric}": value for subset, stats in damping.items()
                        for metric, value in stats.items()}
        cells.append(dict(cell=cell, gap_hz=gap, decay_pair=str(rates),
                          target_snr_db=snr, **summary, **flat_damping))
        rows.extend(group)
    primary_rows = [row for row in rows if row["gap"] in (5, 9)
                    and row["rates"] == [7, 11] and row["target_snr_db"] == 35]
    primary = summarize(primary_rows)
    gain = (primary["pencil"] - primary["hann"]) / primary["trials"]
    overall = summarize(rows)
    all_damping = overall["damping"]["all_two_pencil_modes"]
    matched_damping = overall["damping"]["both_frequencies_within_tolerance"]
    all_gain = 1 - all_damping["fitted_mae_per_s"] / all_damping["pencil_mae_per_s"]
    matched_change = matched_damping["fitted_mae_per_s"] / matched_damping["pencil_mae_per_s"] - 1
    report = {
        "runtime": {"python": platform.python_version(), "numpy": np.__version__,
                    "scipy": scipy.__version__},
        "overall": overall,
        "v3_damping": {"all_complete_relative_mae_reduction": all_gain,
                       "frequency_matched_relative_mae_increase": matched_change,
                       "passes_protocol": all_gain >= 0.25 and matched_change <= 0.10},
        "primary": dict(primary, gain=gain, threshold=0.25, supported=gain >= 0.25),
    }
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".hankel-stage-", dir=destination) as staging_name:
        staging = Path(staging_name)
        with (staging / "cells.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(cells[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(cells)
        with (staging / "trials.jsonl").open("w", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, allow_nan=False) + "\n")
        (staging / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if compare_damping:
            comparison = damping_comparison(rows, base_seed)
            (staging / COMPARISON_NAME).write_text(
                json.dumps(comparison, indent=2, allow_nan=False) + "\n", encoding="utf-8"
            )
        publish_outputs(staging, destination, names)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for CSV, JSONL and summary")
    parser.add_argument("--base-seed", type=int, default=BASE_SEED,
                        help="first of 32 consecutive nonnegative PCG64 seeds (default: %(default)s)")
    parser.add_argument("--compare-damping", action="store_true",
                        help=f"also write {COMPARISON_NAME} with the paired raw/clipped/refit comparison")
    args = parser.parse_args()
    try:
        report = run(args.out, base_seed=args.base_seed, compare_damping=args.compare_damping)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
