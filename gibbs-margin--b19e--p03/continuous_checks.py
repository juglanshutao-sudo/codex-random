"""Evaluate V3 bounds and full-period errors against finer samples and quadrature."""
import argparse
import csv
from pathlib import Path

import numpy as np

from diagnostics import continuum_metrics
from gibbs import METHODS, analyze, pulse_coefficients, synthesize, weights
from margin import BUDGETS, DUTIES


def quadrature_error(duty, budget, method):
    """Integrate in phase space with Gauss-Legendre panels split at both jumps."""
    coeff = pulse_coefficients(duty, budget) * weights(method, budget)
    nodes, weights16 = np.polynomial.legendre.leggauss(16)
    total = 0.0
    for a, b, target in [(0, duty, 1), (duty, 1, 0)]:
        count = max(1, int(np.ceil(2 * budget * (b - a))))
        h = (b - a) / count
        phase = a + h * (np.arange(count)[:, None] + (nodes + 1) / 2)
        residual = synthesize(duty, coeff, phase) - target
        total += h / 2 * np.sum(residual**2 * weights16)
    return float(total)


def run():
    # The additional case places the peak off a minimally legal custom grid.
    cases = [(d, k, 8192) for d in DUTIES for k in BUDGETS] + [(0.22, 14, 30)]
    for duty, budget, points in cases:
        for method in METHODS:
            row = analyze(duty, budget, points, method)
            metrics = continuum_metrics(row)
            dense = analyze(duty, budget, 4 * points, method)
            dense_metrics = continuum_metrics(dense)
            quadrature = quadrature_error(duty, budget, method)
            assert abs(quadrature - metrics["mean_squared_error"]) < 1e-12
            assert metrics["excursion_lower"] - 1e-12 <= dense["excursion"] <= metrics["excursion_upper"] + 1e-12
            assert abs(16 * dense_metrics["grid_error_bound"] - metrics["grid_error_bound"]) < 1e-14
            yield dict(duty=duty, budget=budget, points=points, method=method, **metrics,
                       denser_excursion=dense["excursion"], quadrature_mse=quadrature)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_csv", type=Path)
    args = parser.parse_args()
    rows = list(run())
    with args.output_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
