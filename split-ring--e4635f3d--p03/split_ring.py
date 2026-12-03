"""Equal-dose, registered photon-pair experiment. The manifest fixes all settings."""
import argparse
import csv
import itertools
import json
import math

from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

METHODS = ("split", "stationary", "shift", "repeat_shift")
THRESHOLD = 1 / 7


def check(config):
    required = {"sizes", "doses", "amplitudes", "cutoff_fraction", "stripe_frequency",
                "shifts", "trials", "seed", "primary", "flat_control"}
    if set(config) != required:
        raise ValueError("config keys differ: " + str(set(config) ^ required))
    for name in ("sizes", "doses", "amplitudes"):
        values = config[name]
        if not isinstance(values, list) or not values or len(values) != len(set(values)):
            raise ValueError(f"{name} needs a nonempty list of distinct numbers")
        if any(type(v) not in (float, int) or not math.isfinite(v) for v in values):
            raise ValueError(f"{name} must be finite")
    if any(type(n) != int or n < 16 or n % 2 for n in config["sizes"]):
        raise ValueError("each size must be even and >= 16")
    if min(config["doses"]) <= 0 or min(config["amplitudes"]) < 0 or max(config["amplitudes"]) >= .5:
        raise ValueError("dose > 0 and 0 <= amplitude < 0.5 required")
    if type(config["trials"]) != int or config["trials"] < 1 or type(config["seed"]) != int or config["seed"] < 0:
        raise ValueError("trials must be a positive integer, seed a nonnegative integer")
    shifts = config["shifts"]
    if not isinstance(shifts, list) or len(shifts) != 2 or any(type(v) != int for v in shifts):
        raise ValueError("supply two integer shifts along x")
    if type(config["flat_control"]) != bool:
        raise ValueError("flat_control must be boolean")
    for n in config["sizes"]:
        k = n * config["stripe_frequency"]
        c = int(n * config["cutoff_fraction"])
        if k != round(k) or not 1 <= c < k - .5 < n / 2 - 1:
            raise ValueError("choose an on-grid stripe beyond the cutoff and below Nyquist")
    if list(config["primary"]) not in [list(p) for p in itertools.product(
            config["sizes"], config["doses"], config["amplitudes"])]:
        raise ValueError("primary must be a [size, dose, amplitude] in the grid")


class Rings:
    """Integer-radius shells. Weight conjugate columns in the real FFT."""
    def __init__(self, n):
        self.n = n
        y = np.fft.fftfreq(n)[:, None] * n
        x = np.fft.rfftfreq(n)[None, :] * n
        self.radius = np.hypot(x, y)
        self.index = np.floor(self.radius + .5).astype(int).ravel()
        self.weights = np.ones_like(self.radius)
        self.weights[:, 1:-1] = 2
        self.count = self.sum(np.ones_like(self.radius))

    def sum(self, field):
        return np.bincount(self.index, weights=(field * self.weights).ravel())[:self.n // 2]

    def frc(self, a, b):
        num = self.sum((a * b.conj()).real)
        den = np.sqrt(self.sum(np.abs(a)**2) * self.sum(np.abs(b)**2))
        return np.divide(num, den, out=np.full(den.shape, np.nan), where=den > 0)


def make_target(rings, cutoff, seed):
    noise = np.random.default_rng([seed, rings.n, 920]).normal(size=(rings.n, rings.n))
    spectrum = np.fft.rfft2(noise)
    spectrum[rings.radius > cutoff] = 0
    spectrum[0, 0] = 0
    field = np.fft.irfft2(spectrum, s=noise.shape)
    return field * (.5 / np.abs(field).max())


def first_crossing(values):
    """First above-to-below transition followed by >=3 subthreshold rings; interpolate."""
    for i in range(2, len(values) - 2):
        previous = values[i - 1]
        if previous >= THRESHOLD and np.all(values[i:i + 3] < THRESHOLD):
            return i - 1 + (previous - THRESHOLD) / (previous - values[i])
    return np.nan


def wilson(k, n):
    if n == 0:
        return (None, None)
    z = 1.959963984540054
    p = k / n
    denominator = 1 + z*z/n
    center = (p + z*z/(2*n)) / denominator
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / denominator
    return max(0., center-half), min(1., center+half)


def simulate(config, n, dose, amp, flat, directory):
    rings = Rings(n)
    cutoff = int(n * config["cutoff_fraction"])
    stripe_ring = round(n * config["stripe_frequency"])
    target = np.zeros((n, n)) if flat else make_target(rings, cutoff, config["seed"])
    stripe = amp * np.cos(2*np.pi*stripe_ring*np.arange(n)/n)
    shifts = [0, *config["shifts"]]
    means = [dose/2 * (1 + np.roll(target, s, axis=1) + stripe) for s in shifts]
    curves = np.empty((config["trials"], len(METHODS), n//2), dtype=float)
    # IEEE-754 identities keep a cell's draws identical when reordering/subsetting the grid.
    cell_words = np.asarray([dose, amp], dtype="<f8").view("<u4").tolist()
    save_example = not flat and [n, dose, amp] == config["primary"]
    for trial in range(config["trials"]):
        rng = np.random.default_rng([config["seed"], n, *cell_words, int(flat), trial])
        total = rng.poisson(2*means[0])
        left = rng.binomial(total, .5)
        right = total - left
        curves[trial, 0] = rings.frc(np.fft.rfft2(left), np.fft.rfft2(right))
        anchor = rng.poisson(means[0])
        first = np.fft.rfft2(anchor)
        companions = []
        for j, (s, mean) in enumerate(zip(shifts, means), 1):
            measured = rng.poisson(mean)
            restored = np.roll(measured, -s, axis=1)
            curves[trial, j] = rings.frc(first, np.fft.rfft2(restored))
            if save_example and trial == 0:
                companions.append(restored)
        if save_example and trial == 0:
            np.savez_compressed(directory/"exposure.npz", target=target, stripe=stripe,
                                split_a=left, split_b=right, independent_a=anchor,
                                registered_b=np.stack(companions))
    return rings, target, stripe_ring, curves


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def run(config, directory):
    summary, cells = [], []
    grid = [(n, d, a, False) for n, d, a in itertools.product(
        config["sizes"], config["doses"], config["amplitudes"])]
    if config["flat_control"]:
        n, dose, amp = config["primary"]
        grid.extend((n, dose, a, True) for a in sorted({0., amp}))
    for i, (n, dose, amp, flat) in enumerate(grid):
        name = f"cell-{i:02d}.npz"
        rings, target, k, curves = simulate(config, n, dose, amp, flat, directory)
        truth = rings.sum(np.abs(np.fft.rfft2(target))**2) / n**4
        crossings = np.array([[first_crossing(c) for c in row] for row in curves])
        # DC is retained for bookkeeping and excluded from crossing/plots.
        np.savez_compressed(directory/name, frc=curves.astype("f4"), crossing=crossings,
                            truth_power=truth, ring_modes=rings.count.astype(int))
        cell = dict(cell=name, size=n, dose=dose, amplitude=amp, flat=flat, stripe_ring=k,
                    optical_cutoff=int(n*config["cutoff_fraction"]))
        cells.append(cell)
        for j, method in enumerate(METHODS):
            vals = curves[:, j, k]
            finite = vals[np.isfinite(vals)]
            hits = int((finite > THRESHOLD).sum())
            count = len(finite)
            lo, hi = wilson(hits, count)
            crossing = crossings[:, j]
            ok = np.isfinite(crossing)
            summary.append(dict(**cell, method=method, trials=len(vals), hits=hits,
                                valid=count, undefined=len(vals)-count, wilson_low=lo, wilson_high=hi,
                                mean_frc=finite.mean() if count else None,
                                median_crossing_ring=np.median(crossing[ok]) if ok.any() else None,
                                no_crossing=int((~ok).sum())))
        print(f"{i+1}/{len(grid)} {name} n={n} dose={dose} amp={amp} flat={flat}", flush=True)
    write_csv(directory/"summary.csv", summary)
    manifest = dict(config=config, methods=METHODS, threshold=THRESHOLD, cells=cells,
                    python=sys.version.split()[0], numpy=np.__version__)
    (directory/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config", type=Path)
    p.add_argument("out", type=Path, help="new output directory")
    args = p.parse_args()
    try:
        config = json.loads(args.config.read_text())
        check(config)
        if args.out.exists():
            raise ValueError(f"output exists: {args.out}; choose a new directory")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix=".split-ring-", dir=args.out.parent))
        try:
            run(config, tmp)
            tmp.rename(args.out)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        p.exit(2, f"split_ring: {exc}\n")


if __name__ == "__main__":
    main()
