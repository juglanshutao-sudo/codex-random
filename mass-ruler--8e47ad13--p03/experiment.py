"""Reproduce a paired histogram nearest-neighbor experiment on the ordered line."""
import argparse
import csv
import gzip
import io
from contextlib import contextmanager
from fractions import Fraction
from itertools import product
from math import sqrt
from pathlib import Path

import numpy as np

FRACTIONS = [Fraction(1, k) for k in (32, 16, 8, 4)]
REPLICATES = 1024
SEED = 731401


def histograms(width, shift, distance, fraction):
    """Exact frequency weights; the three vectors have the same integer mass."""
    length = max(shift, distance) + width
    p, s, c = np.zeros((3, length), dtype=np.int64)
    num, den = fraction.numerator, fraction.denominator
    p[:width] = den
    s[shift:shift + width] = den
    c[:width] = den - num
    c[distance:distance + width] += num
    return p, s, c


def distances(ref, candidate):
    """Return numerators for W1 and twice TV, for equal-mass unit-grid counts."""
    difference = ref - candidate
    cumulative = np.cumsum(difference, axis=-1)
    return np.abs(cumulative[..., :-1]).sum(axis=-1), np.abs(difference).sum(axis=-1)


def choice(margin):
    """Positive means candidate S costs less."""
    if margin > 0:
        return "S"
    if margin < 0:
        return "C"
    return "tie"


def exact_case(w, s, d, e):
    ref, shifted, mixture = histograms(w, s, d, e)
    ws_num, ts_num = distances(ref, shifted)
    wc_num, tc_num = distances(ref, mixture)
    total = int(ref.sum())
    ws, wc = [Fraction(int(x), total) for x in (ws_num, wc_num)]
    ts, tc = [Fraction(int(x), 2 * total) for x in (ts_num, tc_num)]
    if (ws, wc, ts, tc) != (s, e*d, min(Fraction(s, w), 1), e):
        raise ArithmeticError("Constructed distances disagree with the population prediction")
    return dict(width=w, shift=s, distance=d, fraction=str(e), W1_S=ws, W1_C=wc,
                TV_S=ts, TV_C=tc, W1=choice(wc-ws), TV=choice(tc-ts))


def wilson(hits, total):
    z = 1.959963984540054
    p = hits / total
    denom = 1 + z*z/total
    center = (p + z*z/(2*total))/denom
    radius = z * sqrt(p*(1-p)/total + z*z/(4*total*total))/denom
    return max(0, center-radius), min(1, center+radius)


def simulate(w, s, d, e, n, reps, seed):
    sequence = np.random.SeedSequence([seed, w, s, d, e.numerator, e.denominator, n])
    rng = np.random.Generator(np.random.PCG64(sequence))
    hist = histograms(w, s, d, e)
    ref, shifted, mixture = [rng.multinomial(n, counts/counts.sum(), size=reps) for counts in hist]
    ws, ts = distances(ref, shifted)
    wc, tc = distances(ref, mixture)
    return wc-ws, tc-ts, mixture[:, d:d+w].sum(axis=1)


def summarize(margins, population):
    counts = dict(S=int((margins > 0).sum()), C=int((margins < 0).sum()),
                  tie=int((margins == 0).sum()))
    summary = dict(counts)
    for label, hits in counts.items():
        lower, upper = wilson(hits, len(margins))
        summary[label+"_lo"] = round(lower, 8)
        summary[label+"_hi"] = round(upper, 8)
    summary["matches"] = "" if population == "tie" else counts[population]
    return summary


def table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


@contextmanager
def raw_file(path):
    with path.open("wb") as binary, gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as zipped:
        with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as stream:
            yield csv.writer(stream, lineterminator="\n")


def run(output, reps, seed):
    output.mkdir(exist_ok=True, parents=True)
    grid = [exact_case(*args) for args in product((2, 4, 8), (1, 2), (8, 16, 32), FRACTIONS)]
    table(output/"population.csv", grid)
    cells = list(product((8, 16, 32), FRACTIONS))
    cells.extend((16, Fraction(i, 256)) for i in (15, 17))
    summaries = []
    with raw_file(output/"trials.csv.gz") as raw:
        raw.writerow(("distance", "fraction", "n", "trial", "W1_margin_num", "TV_margin_num", "remote"))
        for d, e in cells:
            population = exact_case(4, 1, d, e)
            for n in (16, 64, 512):
                water, variation, remote = simulate(4, 1, d, e, n, reps, seed)
                raw.writerows((d, str(e), n, i, int(a), int(b), int(k))
                              for i, (a,b,k) in enumerate(zip(water, variation, remote)))
                for metric, margins in (("W1", water), ("TV", variation)):
                    row = dict(distance=d, fraction=str(e), n=n, reps=reps, seed=seed, metric=metric,
                               population=population[metric], remote_misses=int((remote == 0).sum()),
                               p_miss=float((1-e)**n))
                    row.update(summarize(margins, population[metric]))
                    summaries.append(row)
    table(output/"summary.csv", summaries)
    print(f"{len(grid)} population comparisons; {len(cells)*3*reps} paired trials; {len(summaries)} summaries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for generated CSV files")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--reps", type=int, default=REPLICATES, help="independent trials per cell")
    args = parser.parse_args()
    if args.reps < 1 or args.seed < 0:
        parser.error("reps must be positive and seed non-negative")
    run(args.out, args.reps, args.seed)
