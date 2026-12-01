"""Heat Compass. Real-space and Fourier solvers for the unit square torus."""
import argparse
import csv
import math
from fractions import Fraction
from pathlib import Path
import sys

import numpy as np


METHODS = ("fd-forward", "spectral-backward", "fd-backward", "fd-exact-time")


def tuned_ratio(p, q):
    if not (p or q):
        raise ValueError("the constant mode has no decay to tune")
    return (p**4 + q**4) / (6*(p*p+q*q)**2)


def cosine(n, p, q):
    points = np.arange(n) / n
    return np.cos(2*np.pi*(p*points[:, None] + q*points[None, :]))


def _forward(field, ratio):
    neighbors = np.roll(field, 1, axis=0) + np.roll(field, -1, axis=0)
    neighbors += np.roll(field, 1, axis=1) + np.roll(field, -1, axis=1)
    return field + ratio*(neighbors-4*field)


def advance(initial, method, ratio, steps):
    """Advance an N×N field for integer steps. Return final field and peak mean drift."""
    field = np.array(initial, dtype=float, copy=True)
    if field.ndim != 2 or field.shape[0] != field.shape[1] or field.shape[0] < 2:
        raise ValueError("expected a square 2-D grid with at least two points per side")
    if not np.isfinite(field).all() or not (math.isfinite(ratio) and ratio > 0):
        raise ValueError("finite initial data and a positive finite ratio are required")
    if not isinstance(steps, (int, np.integer)) or steps < 1 or method not in METHODS:
        raise ValueError("expected a supported method and a positive integer step count")
    n = field.shape[0]
    initial_mean = field.mean()
    drift = 0.
    with np.errstate(over="raise", invalid="raise"):
        if method == "fd-forward":
            for _ in range(steps):
                field = _forward(field, ratio)
                drift = max(drift, abs(field.mean()-initial_mean))
            return field, float(drift)

        wave = 2*np.pi*np.fft.fftfreq(n)
        symbol = wave**2 if method == "spectral-backward" else 4*np.sin(wave/2)**2
        z = ratio*(symbol[:, None] + symbol[None, :])
        spectrum = np.fft.rfft2(field)
        z = z[:, :spectrum.shape[1]]
        if method == "fd-exact-time":
            field = np.fft.irfft2(spectrum*np.exp(-steps*z), s=(n, n))
            return field, float(abs(field.mean()-initial_mean))
        gain = 1/(1+z)
        for _ in range(steps):
            spectrum *= gain
            # Fourier storage represents the spatial average directly.
            drift = max(drift, abs(spectrum[0, 0].real/(n*n)-initial_mean))
        field = np.fft.irfft2(spectrum, s=(n, n))
        return field, float(max(drift, abs(field.mean()-initial_mean)))


def simulate(n, ratio, steps, modes, method):
    """Compare sampled cosine data with the corresponding continuum solution."""
    if not 1 <= len(modes) <= 2:
        raise ValueError("the experiment reports one or two distinct cosine modes")
    if len({min((p, q), (-p, -q)) for p, q, _ in modes}) != len(modes):
        raise ValueError("each cosine direction must have a distinct basis function")
    t = steps*ratio/n**2
    initial = np.full((n, n), 2.)
    exact = np.full_like(initial, 2.)
    components = []
    for p, q, amplitude in modes:
        if not (p or q) or 2*max(abs(p), abs(q)) >= n:
            raise ValueError("use a nonconstant mode strictly below Nyquist on each axis")
        basis = cosine(n, p, q)
        target = amplitude*math.exp(-4*math.pi**2*(p*p+q*q)*t)
        if not math.isfinite(target) or abs(target) <= 100*np.finfo(float).eps:
            raise ValueError("decay falls below the experiment's amplitude resolution; reduce elapsed time or change the amplitude")
        components.append((basis, target))
        initial += amplitude*basis
        exact += target*basis
    got, drift = advance(initial, method, ratio, steps)
    errors = []
    for basis, target in components:
        # Orthogonality on the periodic grid gives the signed amplitude.
        amplitude = np.mean((got-2.)*basis)/np.mean(basis**2)
        errors.append(float(abs(amplitude/target-1)))
    relative_rms = math.sqrt(float(np.mean((got-exact)**2) / np.mean((exact-2.)**2)))
    return dict(method=method, n=n, ratio=ratio, steps=steps, time=t,
                relative_rms=relative_rms, first_mode_error=errors[0],
                second_mode_error=errors[1] if len(errors)>1 else "", mass_drift=drift)


def ratio_arg(text):
    if text == "tuned":
        return text
    try:
        ratio = float(Fraction(text))
    except (ValueError, ZeroDivisionError, OverflowError):
        raise argparse.ArgumentTypeError("expected a positive fraction, decimal or 'tuned'") from None
    if not math.isfinite(ratio) or ratio <= 0:
        raise argparse.ArgumentTypeError("ratio must be finite and positive")
    return ratio


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    probe = commands.add_parser("probe", help="measure a selected mode on three successive grids")
    probe.add_argument("--mode", type=int, nargs=2, metavar=("P", "Q"), default=(1, 0))
    probe.add_argument("--ratio", type=ratio_arg, default="tuned")
    probe.add_argument("--base-grid", type=int, default=24)
    probe.add_argument("--base-steps", type=int, default=36)
    study = commands.add_parser("study", help="regenerate the complete registered experiment")
    study.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "study":
            from study import run
            run(args.output)
            return
        p, q = args.mode
        ratio = tuned_ratio(p, q) if args.ratio == "tuned" else args.ratio
        if args.base_grid < 2 or args.base_steps < 1:
            raise ValueError("grid must have at least 2 points and step count must be positive")
        rows = [simulate(args.base_grid*2**i, ratio, args.base_steps*4**i, [(p, q, 1.)], method)
                for method in METHODS for i in range(3)]
        writer = csv.DictWriter(sys.stdout, fieldnames=[*rows[0], "order"], lineterminator="\n")
        writer.writeheader()
        previous = None
        for row in rows:
            row["order"] = ""
            if previous and previous["method"] == row["method"] and min(previous["relative_rms"], row["relative_rms"]) > 0:
                row["order"] = math.log2(previous["relative_rms"]/row["relative_rms"])
            writer.writerow(row)
            previous = row
    except (ValueError, FloatingPointError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
