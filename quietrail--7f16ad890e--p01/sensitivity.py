"""Post-registration probes for moving idle lines and headroom on either PCM rail."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from quietrail import FS, HIGH, LOW, N, SEEDS, quantize, spectrum, tpdf


def comb_probe(level, samples=N):
    """Measure the complete coherent comb produced by a rational DC input."""
    period = level.denominator
    if period <= 1 or samples % period:
        raise ValueError("the capture must contain an integer number of nontrivial periods")
    if 1500 * samples % FS:
        raise ValueError("the capture must resolve the 1500 Hz comparison bin exactly")
    x = np.full(samples, float(level))
    frequencies, _ = spectrum(x)
    first_bin = samples // period
    # Harmonics at multiples of the actual fundamental, including Nyquist.
    teeth = np.arange(first_bin, frequencies.size, first_bin)
    baseline, *_ = quantize(x, np.zeros(samples), True)
    _, power = spectrum(baseline.astype(float) - x)
    if not np.array_equal(baseline, np.tile(baseline[:period], samples // period)):
        raise ValueError("measured undithered output is not periodic at the predicted period")
    fixed_bin = int(1500 * samples / FS)
    for seed in SEEDS:
        shaped, *_ = quantize(x, tpdf(seed, samples), True)
        _, dithered = spectrum(shaped.astype(float) - x)
        yield dict(level_lsb=str(level), period_samples=period, fundamental_hz=FS / period,
                   seed=seed, ef_comb_lsb2=float(power[teeth].sum()),
                   ef_outside_comb_lsb2=float(np.delete(power, teeth).sum()),
                   ef_1500hz_lsb2=float(power[fixed_bin]),
                   dithered_comb_lsb2=float(dithered[teeth].sum()),
                   dithered_full_lsb2=float(dithered.sum()))


def white_clip_probability(headroom):
    """Tail of D=U1-U2 at headroom+1/2; input is on or inside a rail."""
    if not np.isfinite(headroom) or headroom < 0:
        raise ValueError("headroom must be finite and nonnegative")
    return 0.5 * max(0.0, 0.5 - headroom) ** 2


def rail_probe(headroom):
    theory = white_clip_probability(headroom)
    for seed in SEEDS:
        noise = tpdf(seed, N)
        for rail, signal in (("upper", HIGH - headroom), ("lower", LOW + headroom)):
            x = np.full(N, signal)
            for method, feedback in (("tpdf", False), ("ef_tpdf", True)):
                _, low, high, _, _ = quantize(x, noise, feedback)
                yield dict(rail=rail, headroom_lsb=headroom, method=method, seed=seed,
                           requested_outside=low + high, samples=N,
                           observed_fraction=(low + high) / N,
                           white_theory=theory if not feedback else "")


def write_csv(path, rows):
    first = next(rows)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=first, lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True,
                        help="new directory for both result tables")
    out = parser.parse_args().out
    if out.exists():
        parser.error("output already exists; choose a new directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    levels = [Fraction(p, q) for p, q in ((1, 8), (1, 16), (1, 32), (1, 64),
                                           (3, 16), (-3, 32))]
    with TemporaryDirectory(dir=out.parent, prefix=".quietrail-") as stage:
        result = Path(stage) / "tables"
        result.mkdir()
        write_csv(result / "idle-combs.csv", (row for level in levels for row in comb_probe(level)))
        write_csv(result / "rail-headroom.csv", (row for gap in (0, .125, .25, .5, .75, 1, 2)
                                                 for row in rail_probe(gap)))
        result.rename(out)


if __name__ == "__main__":
    main()
