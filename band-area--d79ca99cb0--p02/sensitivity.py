"""Factorial, paired stress test of sampling density and AsLS smoothing strength."""

import argparse
from pathlib import Path

import numpy as np

from band_area import CASES, estimates, gaussian_area, grid, integral, simulate, write_csv


P = .01
LAMBDAS = (1e4, 1e5, 1e6)
GRIDS = ("uniform", "warped", "mirrored")
SEEDS = range(5001, 5065)
# Negligible solver-rounding differences on nominally identical uniform grids.
TIE_PP = 1e-6


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    summaries = []
    for case, (peaks, (low, high)) in CASES.items():
        truth = gaussian_area(peaks, low, high)
        rows = []
        for sampling in GRIDS:
            x = grid(sampling)
            spectra = [simulate(x, peaks, seed) for seed in SEEDS]
            for lam in LAMBDAS:
                differences, index_errors, uniform_errors, control_errors = [], [], [], []
                for seed, (y, base, _) in zip(SEEDS, spectra):
                    fits = estimates(x, y, lam, P)
                    index = integral(x, y - fits["asls_index"], low, high)
                    uniform = integral(x, y - fits["asls_uniform"], low, high)
                    control = integral(x, y - base, low, high)
                    ei, eu, ec = (100 * abs(a - truth) / truth for a in (index, uniform, control))
                    differences.append(ei - eu)
                    index_errors.append(ei)
                    uniform_errors.append(eu)
                    control_errors.append(ec)
                    rows.append(dict(grid=sampling, lambda_=int(lam), seed=seed, truth=truth,
                                     index_area=index, uniform_area=uniform, known_area=control))
                delta = np.array(differences)
                summaries.append(dict(case=case, grid=sampling, lambda_=int(lam), n=len(delta),
                                      median_abs_index_pct=np.median(index_errors),
                                      median_abs_uniform_pct=np.median(uniform_errors),
                                      median_abs_known_pct=np.median(control_errors),
                                      median_paired_delta_pp=np.median(delta),
                                      uniform_wins=int(np.sum(delta > TIE_PP)),
                                      ties=int(np.sum(abs(delta) <= TIE_PP)),
                                      index_wins=int(np.sum(delta < -TIE_PP))))
        write_csv(out / f"{case}.csv", rows)
    write_csv(out / "summary.csv", summaries)
    print(f"{len(summaries)} settings, {len(summaries)*len(SEEDS)} paired area records")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("sensitivity"))
    run(parser.parse_args().out)
