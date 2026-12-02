"""Exact finite-record moments for Gaussian white or random-walk frequency noise."""
import argparse
import csv
from dataclasses import dataclass
from fractions import Fraction
from math import comb
from pathlib import Path
import sys


@dataclass(frozen=True)
class Moments:
    valid: int
    candidates: int
    mean: Fraction | None
    estimator_variance: Fraction | None
    effective_df: Fraction | None


def kernel_product(m, lag, model):
    """Shifted inner product of *unnormalized* contrast weights at lag >= 0."""
    if model == "white":
        if lag <= m:
            return 2*m - 3*lag
        return min(0, lag - 2*m)
    # The walk contrast weights are the convolution of two width-m boxes.
    # Their autocorrelation is a symmetric four-box convolution.
    k = 2*m - 2 - lag
    if k < 0:
        return 0
    product = comb(k+3, 3)
    if k >= m:
        product -= 4*comb(k-m+3, 3)
    return product


def gaussian_moments(trace, m, method, model):
    """Unit Gaussian innovations, conditioned on a fixed observation mask."""
    if model not in ("white", "walk"):
        raise ValueError("model must be white or walk")
    starts = trace.starts(m, method)
    valid = list(trace.valid_starts(m, starts))
    count = len(valid)
    if count == 0:
        return Moments(0, len(starts), None, None, None)

    stride = starts.step
    span = (valid[-1] - valid[0]) // stride
    # A complete progression has K-j pairs at distance j. Holes require
    # counting the intersection of the mask with a shifted copy of itself.
    mask = None
    if span + 1 != count:
        packed = bytearray(span//8 + 1)
        for start in valid:
            index = (start-valid[0]) // stride
            packed[index//8] |= 1 << (index % 8)
        mask = int.from_bytes(packed, "little")

    zero_lag = kernel_product(m, 0, model)
    sum_products_squared = count * zero_lag**2
    last_lag = 2*m-1 if model == "white" else 2*m-2
    for j in range(1, min(span, last_lag//stride) + 1):
        pairs = count-j if mask is None else (mask & (mask >> j)).bit_count()
        product = kernel_product(m, j*stride, model)
        sum_products_squared += 2*pairs*product**2

    mean = Fraction(zero_lag, 2*m*m)
    variance = Fraction(sum_products_squared, 2*count**2*m**4)
    return Moments(count, len(starts), mean, variance, 2*mean**2/variance)


def compare_study(summary, stream):
    """Join the post-study analytic control with every empirical condition."""
    from clockscatter import Trace
    from experiment import models

    masks = {key: Trace(data) for key,data in models(0).items()}
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("scenario","m","method","valid_terms","effective_df","theory_mean",
                     "theory_estimator_variance","empirical_estimator_variance","empirical_over_theory"))
    with summary.open(newline="", encoding="utf-8") as infile:
        for row in csv.DictReader(infile):
            scenario = row["model"]
            model = "walk" if scenario == "walk" else "white"
            m = int(row["m"])
            result = gaussian_moments(masks[scenario], m, row["method"], model)
            sample = row["estimator_variance"]
            theory = result.estimator_variance
            fields = [result.effective_df, result.mean, theory]
            writer.writerow((scenario,m,row["method"],result.valid,
                             *(float(x) if x is not None else None for x in fields),
                             sample, float(sample)/float(theory) if sample else None))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare finite Gaussian theory with the frozen study")
    parser.add_argument("summary", type=Path, help="summary.csv from the experiment command")
    compare_study(parser.parse_args().summary, sys.stdout)
