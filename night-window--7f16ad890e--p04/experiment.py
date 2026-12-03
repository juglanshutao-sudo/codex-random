#!/usr/bin/env python3
"""Paired stellar-period injection/recovery experiment. Python 3.10+, NumPy."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
from time import perf_counter

# Matrix operations are tiny. Extra BLAS threads slow down this experiment.
for variable in ["OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ[variable] = "1"
import numpy as np

ROOT = Path(__file__).resolve().parent
FREQ = np.arange(4, 361) / 192
CADENCES = ("narrow", "wide", "regular")
BANDS = {"near": (0.966, 0.976), "far": (1.24, 1.44)}
METHODS = ("gls", "interpolated")
LABELS = ("miss", "truth", "daily_alias", "other")
TEMPLATES, REPEATS = 8, 128
SEED = 40721
PREREG_SHA = "2826759900193e0c0f7516eddbdf8bf1b36ecc0e65af4b07aeba2f28ff681fab"


def rng(*keys):
    return np.random.default_rng(np.random.SeedSequence([SEED, *keys]))


def write_table(path, fields, rows):
    if path.suffix == ".gz":
        with path.open("wb") as binary:
            with gzip.GzipFile(filename="", mode="wb", fileobj=binary, mtime=0) as gz:
                with io.TextIOWrapper(gz, encoding="utf-8", newline="") as out:
                    writer = csv.writer(out, lineterminator="\n")
                    writer.writerow(fields)
                    writer.writerows(rows)
    else:
        with path.open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(fields)
            writer.writerows(rows)


def schedules(template):
    # Four order strata within each night. Pair the quantiles across window sizes.
    q = (np.arange(4) + rng(template, 0).random((24, 4))) / 4
    noon = np.arange(24)[:, None] + 0.5
    return {
        "narrow": (noon + (q - 0.5) / 24).ravel(),
        "wide": (noon + (q - 0.5) * 8 / 24).ravel(),
        "regular": np.arange(96) / 4,
    }


class Spectra:
    def __init__(self, t):
        self.t = t
        self.timings = {"gls": 0.0, "interpolated": 0.0}
        theta = 2 * np.pi * FREQ[:, None] * t
        c, s = np.cos(theta), np.sin(theta)
        self.c = c - c.mean(axis=1, keepdims=True)
        self.s = s - s.mean(axis=1, keepdims=True)
        self.cc = np.sum(self.c**2, axis=1)[:, None]
        self.ss = np.sum(self.s**2, axis=1)[:, None]
        self.cs = np.sum(self.c * self.s, axis=1)[:, None]
        self.det = self.cc * self.ss - self.cs**2
        if np.any(self.det <= 0):
            raise ValueError("singular GLS basis on this schedule")
        self.grid = np.arange(int(np.ceil(t[0] * 16)), int(np.floor(t[-1] * 16)) + 1) / 16
        self.left = np.clip(np.searchsorted(t, self.grid, side="right") - 1, 0, len(t) - 2)
        self.frac = ((self.grid - t[self.left]) / (t[self.left + 1] - t[self.left]))[:, None]
        angles = 2 * np.pi * FREQ[:, None] * self.grid
        self.cos_grid, self.sin_grid = np.cos(angles), np.sin(angles)

    def scores(self, values):
        """Input columns are independent curves. Return frequency-by-curve scores."""
        started = perf_counter()
        y = values - values.mean(axis=0)
        yc, ys = self.c @ y, self.s @ y
        explained = (self.ss * yc**2 - 2 * self.cs * yc * ys + self.cc * ys**2) / self.det
        gls = explained / np.sum(y**2, axis=0)
        self.timings["gls"] += perf_counter() - started
        started = perf_counter()
        uniform = values[self.left] + self.frac * (values[self.left + 1] - values[self.left])
        uniform -= uniform.mean(axis=0)
        real, imag = self.cos_grid @ uniform, self.sin_grid @ uniform
        fourier = (real**2 + imag**2) / (len(self.grid) * np.sum(uniform**2, axis=0))
        self.timings["interpolated"] += perf_counter() - started
        return {"gls": gls, "interpolated": fourier}


def categories(f0, peaks, detected, tolerance):
    aliases = np.abs(f0[:, None] + np.array([-2, -1, 1, 2]))
    eligible = (aliases >= FREQ[0]) & (aliases <= FREQ[-1])
    matches = np.any(eligible & (np.abs(peaks[:, None] - aliases) <= tolerance), axis=1)
    return np.select([~detected, np.abs(peaks - f0) <= tolerance, matches], [0, 1, 2], default=3)


def decision(difference, target):
    random = np.random.default_rng(40722)
    n_template, n_rep = difference.shape
    resampled = np.zeros(2000)
    for block in difference:
        indices = random.integers(0, n_rep, size=(2000, n_rep))
        resampled += block[indices].mean(axis=1) / n_template
    lo, hi = np.quantile(resampled, [0.025, 0.975])
    return {"difference": float(difference.mean()), "ci95": [float(lo), float(hi)],
            "target": target, "positive_pairs": int((difference == 1).sum()),
            "negative_pairs": int((difference == -1).sum()),
            "verdict": "supported" if lo > target else "refuted" if hi < target else "unresolved"}


def checks(curve, spectra):
    """Independent least-squares and complex Fourier calculations."""
    gls_error, fourier_error = [], []
    fast = spectra.scores(curve[:, None])
    uniform = np.interp(spectra.grid, spectra.t, curve)
    uniform -= uniform.mean()
    constant_sse = np.sum((curve - curve.mean())**2)
    for idx in rng(777).choice(len(FREQ), size=14, replace=False):
        omega = 2 * np.pi * FREQ[idx]
        design = np.column_stack((np.ones_like(curve), np.cos(omega * spectra.t), np.sin(omega * spectra.t)))
        residual = curve - design @ np.linalg.lstsq(design, curve, rcond=None)[0]
        gls_error.append(abs(1 - np.sum(residual**2) / constant_sse - fast["gls"][idx, 0]))
        z = np.sum(uniform * np.exp(-1j * omega * spectra.grid))
        p = abs(z)**2 / (len(uniform) * np.sum(uniform**2))
        fourier_error.append(abs(p - fast["interpolated"][idx, 0]))
    return max(gls_error), max(fourier_error)


def run(out):
    if hashlib.sha256((ROOT / "preregistration.md").read_bytes()).hexdigest() != PREREG_SHA:
        raise ValueError("preregistration checksum mismatch")
    out.mkdir(parents=True, exist_ok=True)
    flags, flags_double = {}, {}
    for cadence in CADENCES:
        for band in BANDS:
            for method in METHODS:
                flags[cadence, band, method] = np.zeros((TEMPLATES, REPEATS), dtype=int)
                flags_double[cadence, band, method] = np.zeros((TEMPLATES, REPEATS), dtype=int)
    injections, nulls, thresholds, dates, examples, example_spectra = [], [], [], [], [], []
    errors = []
    timings = {m: 0.0 for m in METHODS}
    started = perf_counter()
    for template in range(TEMPLATES):
        signal_rng = rng(template, 1)
        fractions = signal_rng.uniform(size=REPEATS)
        phases = signal_rng.uniform(0, 2 * np.pi, size=REPEATS)
        noise = signal_rng.normal(size=(96, REPEATS))
        for ci, (cadence, t) in enumerate(schedules(template).items()):
            spectra = Spectra(t)
            tol = 0.5 / np.ptp(t)
            w1 = abs(np.mean(np.exp(2j * np.pi * t)))**2
            dates.extend((template, cadence, obs, time) for obs, time in enumerate(t))
            cut = {}
            for stage, ntrial, stream in [("calibration", 399, 2), ("validation", REPEATS, 3)]:
                y0 = rng(template, stream, ci).normal(size=(96, ntrial))
                for m, powers in spectra.scores(y0).items():
                    ix = powers.argmax(axis=0)
                    maxima = powers[ix, np.arange(ntrial)]
                    if stage == "calibration":
                        cut[m] = np.sort(maxima)[379]
                        thresholds.append((template, cadence, m, w1, tol, cut[m]))
                    nulls.extend((template, cadence, m, stage, i, FREQ[ix[i]], maxima[i], int(maxima[i] > cut[m])) for i in range(ntrial))
            for band, (fl, fh) in BANDS.items():
                f0 = fl + (fh - fl) * fractions
                values = 10 + np.sin(2 * np.pi * t[:, None] * f0 + phases) + noise
                if template == 0:
                    errors.append(checks(values[:, 0], spectra))
                    examples.extend((cadence, band, i, ti, yi, f0[0], phases[0]) for i, (ti, yi) in enumerate(zip(t, values[:, 0])))
                for m, scores in spectra.scores(values).items():
                    ix = scores.argmax(axis=0)
                    peaks = FREQ[ix]
                    maxima = scores[ix, np.arange(REPEATS)]
                    detect = maxima > cut[m]
                    labels = categories(f0, peaks, detect, tol)
                    doubled = categories(f0, peaks, detect, 2 * tol)
                    flags[cadence, band, m][template] = labels
                    flags_double[cadence, band, m][template] = doubled
                    injections.extend((template, cadence, band, i, m, f0[i], phases[i], peaks[i], maxima[i], LABELS[labels[i]], LABELS[doubled[i]]) for i in range(REPEATS))
                    if template == 0:
                        example_spectra.extend((cadence, band, m, f, p, cut[m]) for f, p in zip(FREQ, scores[:, 0]))
            for m in METHODS:
                timings[m] += spectra.timings[m]
    simulated_seconds = perf_counter() - started

    def recovered(k):
        return (flags[k] == 1).astype(int)

    h1 = decision(recovered(("wide", "far", "gls")) - recovered(("wide", "far", "interpolated")), 0.20)
    h2 = decision(recovered(("wide", "near", "gls")) - recovered(("narrow", "near", "gls")), 0.15)
    integer_t = np.arange(24)
    twins = np.max(np.abs(np.sin(2 * np.pi * 0.35 * integer_t + .37) - np.sin(2 * np.pi * 1.35 * integer_t + .37)))
    regular = Spectra(schedules(0)["regular"])
    clean_f = 1.3125
    clean = np.sin(2 * np.pi * clean_f * regular.t + .37)
    clean_peaks = {m: float(FREQ[np.argmax(p)]) for m, p in regular.scores(clean[:, None]).items()}
    numerical = {"max_gls_error": float(np.max(np.array(errors)[:, 0])), "max_fourier_error": float(np.max(np.array(errors)[:, 1])),
                 "integer_day_twin_max_error": float(twins), "uniform_clean_truth": clean_f, "uniform_clean_peaks": clean_peaks}
    if max(numerical["max_gls_error"], numerical["max_fourier_error"], twins) > 1e-12 or not all(abs(f - clean_f) <= .5 / np.ptp(regular.t) for f in clean_peaks.values()):
        raise ValueError(f"failed numerical controls: {numerical}")
    summary = []
    for key, labels in flags.items():
        counts = np.bincount(labels.ravel(), minlength=4)
        summary.append((*key, labels.size, *counts, int(np.sum(flags_double[key] == 1))))
    write_table(out / "injections.csv.gz", ["template","cadence","band","trial","method","true_frequency","phase","peak_frequency","peak_power","class","class_double_tol"], injections)
    write_table(out / "noise.csv.gz", ["template","cadence","method","split","trial","peak_frequency","peak_power","above_cutoff"], nulls)
    write_table(out / "schedules.csv", ["template","cadence","observation","day"], dates)
    write_table(out / "thresholds.csv", ["template","cadence","method","window_power_1_per_day","frequency_tolerance","cutoff"], thresholds)
    write_table(out / "summary.csv", ["cadence","band","method","n",*LABELS,"truth_double_tol"], summary)
    write_table(out / "demo_curves.csv", ["cadence","band","observation","day","brightness","true_frequency","phase"], examples)
    write_table(out / "demo_spectra.csv.gz", ["cadence","band","method","frequency","power","cutoff"], example_spectra)
    write_table(out / "null_validation.csv", ["cadence","method","n","false_alarms"],
                ((c,m,TEMPLATES*REPEATS,sum(row[-1] for row in nulls if row[1:4] == (c,m,"validation"))) for c in CADENCES for m in METHODS))
    report = {"seed": SEED, "bootstrap_seed": 40722, "candidates": len(FREQ),
              "templates": TEMPLATES, "replicates": REPEATS, "calibration_per_template": 399,
              "H1": h1, "H2": h2, "controls": numerical}
    (out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    print("Scoring time (seconds, including validation probes, excluding basis construction):", timings)
    print(f"Simulation loop {simulated_seconds:.2f} s; NumPy {np.__version__}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "results")
    run(parser.parse_args().out)
