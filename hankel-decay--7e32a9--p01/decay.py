"""Reproducible two-mode frequency and damping benchmark."""
import argparse
import csv
import itertools
import json
import platform
from pathlib import Path

import numpy as np

RATE = 1000
SAMPLES = 96
REPLICATES = 32
BASE_SEED = 418357
METHODS = ("pencil", "hann", "rectangular")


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
    return {
        "seed": seed, "gap": gap, "rates": list(rates),
        "snr_db": float(20 * np.log10(np.linalg.norm(clean) / np.linalg.norm(noise))),
        "truth_hz": hz, "pencil_rates": [mode[1] for mode in modes],
        "estimates_hz": estimates,
        "resolved": {
            method: len(estimate) == 2 and all(abs(a - b) <= 2 for a, b in zip(estimate, hz))
            for method, estimate in estimates.items()
        },
    }


def summarize(rows):
    result = {"trials": len(rows)}
    for method in METHODS:
        result[method] = sum(row["resolved"][method] for row in rows)
    pair = [(row["resolved"]["pencil"], row["resolved"]["hann"]) for row in rows]
    result["pencil_only"] = pair.count((True, False))
    result["hann_only"] = pair.count((False, True))
    rate_errors = [
        value - target
        for row in rows if len(row["pencil_rates"]) == 2
        for value, target in zip(row["pencil_rates"], row["rates"])
    ]
    result["incomplete_pencil"] = len(rows) - len(rate_errors) // 2
    result["decay_mae_per_s"] = float(np.mean(np.abs(rate_errors))) if rate_errors else None
    result["decay_largest_signed_error_per_s"] = max(rate_errors, key=abs, default=None)
    return result


def run(destination):
    destination.mkdir(parents=True, exist_ok=True)
    rows = []
    cells = []
    configurations = itertools.product([5, 9, 15, 26], [(7, 11), (22, 33)], [10, 20, 35])
    for cell, (gap, rates, snr) in enumerate(configurations):
        group = [trial(gap, rates, snr, BASE_SEED + i) for i in range(REPLICATES)]
        for index, row in enumerate(group):
            row.update(cell=cell, replicate=index, target_snr_db=snr)
        cells.append(dict(cell=cell, gap_hz=gap, decay_pair=str(rates),
                          target_snr_db=snr, **summarize(group)))
        rows.extend(group)
    primary_rows = [row for row in rows if row["gap"] in (5, 9)
                    and row["rates"] == [7, 11] and row["target_snr_db"] == 35]
    primary = summarize(primary_rows)
    gain = (primary["pencil"] - primary["hann"]) / primary["trials"]
    report = {
        "runtime": {"python": platform.python_version(), "numpy": np.__version__},
        "overall": summarize(rows),
        "primary": dict(primary, gain=gain, threshold=0.25, supported=gain >= 0.25),
    }
    with (destination / "cells.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(cells[0]))
        writer.writeheader()
        writer.writerows(cells)
    with (destination / "trials.jsonl").open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, allow_nan=False) + "\n")
    (destination / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for CSV, JSONL and summary")
    args = parser.parse_args()
    print(json.dumps(run(args.out), indent=2))


if __name__ == "__main__":
    main()
