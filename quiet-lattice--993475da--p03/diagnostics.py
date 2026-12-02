"""Follow-up measurements of coherent error, broadband noise and decoder synchronization."""
import argparse
from pathlib import Path

import numpy as np

from quiet_lattice import METHODS, RATE, SEED, SIZE, TONE_BIN, quantize, save_csv, sine

MULTIPLES = (1, 2, 4)
REPEATS = 48
THEORY_VARIANCE = {"plain": 0.0, "tpdf": 1 / 4, "sub": 1 / 12}


def split_power(coeffs):
    """Sum over harmonics; trial axis first. FFT coefficients include sqrt(2)/N."""
    total = np.mean(np.sum(abs(coeffs)**2, axis=1))
    # All distinct-trial cross-products, computed without building the pair matrix.
    # Subtracting the unbiased sample variance keeps broadband power out in expectation.
    random = np.sum(np.var(coeffs, axis=0, ddof=1))
    return float(total), float(total - random), float(random)


def streams(seed, trial):
    """Draw independent U and V with a shared prefix across record lengths."""
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, 3003, trial])))
    u, v = rng.uniform(-0.5, 0.5, (2, SIZE * max(MULTIPLES)))
    previous = rng.uniform(-0.5, 0.5)
    return u, v, previous


def sync_rows(u, v, previous, trial):
    # At each sample the lagged draw is independent of the present encoder draw.
    # A separate pre-record value supplies its valid predecessor at sample zero.
    delayed = np.r_[previous, u[:-1]]
    rows = []
    for label, x in (("dc_0", np.zeros(SIZE)), ("dc_quarter", np.full(SIZE, .25)),
                     ("dc_half", np.full(SIZE, .5)), ("sine", sine(2.25))):
        codes, _, _ = quantize(x, "sub", u, v)
        p = x - np.floor(x)
        for decoder, offset in (("synced", u), ("late_one", delayed), ("independent", v)):
            error = codes.astype(float) - offset - x
            prediction = 1/12 if decoder == "synced" else 1/12 + np.mean(p * (1 - p))
            rows.append(dict(source=label, decoder=decoder, trial=trial,
                             mean_error=error.mean(), error_power=np.mean(error**2),
                             theory_error_power=prediction))
    return rows


def diagnostics(out, seed):
    out.mkdir(parents=True, exist_ok=True)
    tone = np.tile(sine(2.25), max(MULTIPLES))
    coefficients = {(m, method): [] for m in MULTIPLES for method in METHODS}
    complex_rows, sync = [], []
    for trial in range(REPEATS):
        u, v, previous = streams(seed, trial)
        sync.extend(sync_rows(u[:SIZE], v[:SIZE], previous, trial))
        for m in MULTIPLES:
            n = SIZE * m
            x = tone[:n]
            for method in METHODS:
                _, y, _ = quantize(x, method, u[:n], v[:n])
                bins = np.arange(2, 10) * (TONE_BIN * m)
                z = np.sqrt(2) * np.fft.rfft(y - x)[bins] / n
                coefficients[m, method].append(z)
                for harmonic, value in enumerate(z, 2):
                    complex_rows.append(dict(n=n, method=method, trial=trial, harmonic=harmonic,
                                             real_lsb=value.real, imag_lsb=value.imag))
    results = []
    for m in MULTIPLES:
        plain, _, _ = split_power(np.array(coefficients[m, "plain"]))
        for method in METHODS:
            total, coherent, random = split_power(np.array(coefficients[m, method]))
            n = m * SIZE
            results.append(dict(n=n, bin_hz=RATE/n, method=method, bin_power=total,
                                coherent_power=coherent, incoherent_power=random,
                                analytic_floor=16 * THEORY_VARIANCE[method] / n,
                                reduction_db=10 * np.log10(plain / total)))
    grouped = []
    for source in ("dc_0", "dc_quarter", "dc_half", "sine"):
        for decoder in ("synced", "late_one", "independent"):
            group = [r for r in sync if r["source"] == source and r["decoder"] == decoder]
            grouped.append(dict(source=source, decoder=decoder,
                                error_power=np.mean([r["error_power"] for r in group]),
                                theory_error_power=group[0]["theory_error_power"]))
    save_csv(out / "line-coefficients.csv", complex_rows)
    save_csv(out / "length-summary.csv", results)
    save_csv(out / "sync-trials.csv", sync)
    save_csv(out / "sync-summary.csv", grouped)
    return results, grouped


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if args.seed < 0:
        parser.error("seed must be nonnegative")
    diagnostics(args.out, args.seed)
