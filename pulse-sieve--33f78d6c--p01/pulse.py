"""Search unevenly sampled series on a shared frequency grid (cycles per day)."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

GRID = np.arange(10, 491) / 200
METHODS = ("raw_fourier", "centered_fourier", "floating_ls")


def spectra(t, y, frequencies=GRID):
    """Fourier powers and fraction of centered variance explained by a sinusoid."""
    t, y, frequencies = (np.asarray(a, dtype=float) for a in (t, y, frequencies))
    if t.ndim != 1 or t.shape != y.shape or len(np.unique(t)) < 4:
        raise ValueError("provide one measurement per row and at least four distinct times")
    if not (np.isfinite(t).all() and np.isfinite(y).all() and np.isfinite(frequencies).all()):
        raise ValueError("observations and frequencies must be finite")
    if frequencies.ndim != 1 or not len(frequencies) or np.any(frequencies <= 0):
        raise ValueError("frequencies must be a nonempty positive vector")
    if np.all(y == y[0]):
        raise ValueError("a constant series carries no measured variation")
    t = t - t.min()
    # Overall rescaling preserves normalized power; center first around a data point
    # to retain small fluctuations on top of a large DC level.
    magnitude = np.max(np.abs(y))
    raw = y / magnitude
    # Half-scaling is exact for normal doubles. It keeps opposite extremes'
    # differences finite without obscuring adjacent floats on a high DC level.
    before_centering = np.ldexp(y, -1) if magnitude > np.finfo(float).max / 2 else y
    centered = before_centering - before_centering[0]
    centered /= np.max(np.abs(centered))
    centered -= np.mean(centered)
    result = {m: np.empty(len(frequencies)) for m in METHODS}
    chunksize = max(1, 120000 // len(t))
    for start in range(0, len(frequencies), chunksize):
        chunk = slice(start, start + chunksize)
        angles = 2*np.pi*frequencies[chunk, None]*t
        basis = np.stack([np.cos(angles), np.sin(angles)], axis=-1)
        for method, series in zip(METHODS[:2], (raw, centered)):
            proj = np.einsum("fni,n->fi", basis, series)
            result[method][chunk] = np.sum(proj**2, axis=1) / (len(t) * np.dot(series, series))
        # Eliminate the free intercept by residualizing both design columns.
        basis -= np.mean(basis, axis=1, keepdims=True)
        u, singular, _ = np.linalg.svd(basis, full_matrices=False)
        coeff = np.einsum("fni,n->fi", u, centered)
        coeff[singular < 1e-11 * np.sqrt(len(t))] = 0.
        result["floating_ls"][chunk] = np.sum(coeff**2, axis=1) / np.dot(centered, centered)
    return result


def peak_summary(power, frequencies, span):
    # Include endpoints. Only separate local maxima can be runner-up aliases.
    maxima = np.flatnonzero(
        (power >= np.r_[-np.inf, power[:-1]]) & (power >= np.r_[power[1:], -np.inf])
    )
    ties = maxima[np.isclose(power[maxima], np.max(power), atol=1e-12, rtol=1e-10)]
    best = int(ties[0])
    separated = [best]
    for index in ties[1:]:
        if frequencies[index] - frequencies[separated[-1]] >= 1/span:
            separated.append(int(index))
    others = maxima[np.abs(frequencies[maxima] - frequencies[best]) >= 1/span]
    runner = None
    if len(others):
        best_power = max(power[others])
        runner = int(others[np.isclose(power[others], best_power, atol=1e-12, rtol=1e-10)][0])
    return dict(status="ambiguous" if len(separated) > 1 else "unique",
                peak=float(frequencies[best]), period_days=1/float(frequencies[best]),
                peak_power=float(power[best]),
                runner=None if runner is None else float(frequencies[runner]),
                runner_power=None if runner is None else float(power[runner]),
                tied_peaks=[float(frequencies[index]) for index in separated])


def window_power(t, f=1.):
    t = np.asarray(t, dtype=float)
    return float(abs(np.mean(np.exp(2j*np.pi*f*(t - t.min()))))**2)


def alias_relation(t, first, second):
    """Sufficient sampling equivalence test, independent of measured values."""
    t = np.asarray(t, dtype=float)
    relative = t - t.min()
    for name, freq in (("difference", abs(second - first)), ("sum", first + second)):
        cycles = relative * freq
        residual = float(np.max(np.abs(cycles - np.rint(cycles))))
        if residual <= 1e-10:
            return {"relation": name, "window_frequency": freq, "max_phase_residual_cycles": residual}
    return None


def summarize(t, powers):
    summary = {}
    for method, power in powers.items():
        peak = peak_summary(power, GRID, np.ptp(t))
        # Tied powers may be accidental; test each against the chosen representative.
        peak["sampling_aliases"] = []
        for candidate in peak["tied_peaks"][1:]:
            relation = alias_relation(t, peak["peak"], candidate)
            if relation is not None:
                peak["sampling_aliases"].append({"frequency": candidate, **relation})
        peak["runner_relative_gap"] = None
        if peak["runner"] is not None and peak["peak_power"] > 0:
            gap = (peak["peak_power"] - peak["runner_power"]) / peak["peak_power"]
            peak["runner_relative_gap"] = max(0., gap)
        summary[method] = peak
    return summary


def diagnose(t, y):
    return summarize(t, spectra(t, y))


def classify(result, truth, span):
    if len(result["tied_peaks"]) > 1:
        return "ambiguous"
    estimate = result["peak"]
    tolerance = .5/span
    if abs(estimate - truth) <= tolerance:
        return "recovered"
    # This bound includes all positive reflected and translated aliases in band.
    max_shift = math.ceil(GRID[-1] + truth)
    for k in range(-max_shift, max_shift + 1):
        if k and abs(abs(truth + k) - estimate) <= tolerance:
            return "daily_alias"
    return "other"


def scan(path, spectrum_path=None):
    if spectrum_path and Path(spectrum_path).resolve() == Path(path).resolve():
        raise ValueError("spectrum output must use a different path from the input CSV")
    with Path(path).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or not {"time_days", "value"}.issubset(rows[0]):
        raise ValueError("CSV requires a time_days,value header and numeric rows")
    t, y = (np.array([float(row[key]) for row in rows]) for key in ("time_days", "value"))
    powers = spectra(t, y)
    if spectrum_path:
        with Path(spectrum_path).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("frequency", *METHODS, "sampling_window_power"))
            window = (window_power(t, f) for f in GRID)
            writer.writerows(zip(GRID, *(powers[m] for m in METHODS), window))
    return {"observations": len(y), "span_days": float(np.ptp(t)),
            "daily_window_power": window_power(t),
            "twice_daily_window_power": window_power(t, 2.),
            "methods": summarize(t, powers)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", help="UTF-8 CSV with time_days,value columns")
    parser.add_argument("--spectrum", help="write all trial frequencies and powers to CSV")
    args = parser.parse_args()
    try:
        print(json.dumps(scan(args.csv, args.spectrum), indent=2, allow_nan=False))
    except (ValueError, OSError, TypeError) as error:
        parser.exit(2, f"Input error: {error}\n")
