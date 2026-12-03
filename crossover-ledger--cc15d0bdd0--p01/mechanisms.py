"""Alternative explanations for identical crossover means and conditional error covariance."""
import argparse
from pathlib import Path

import numpy as np

from crossover import Design, period_means, summarize
from study import csv_rows


def second_period_row(sequence):
    """Columns for common practice, half carryover gap, and half period-by-device gap."""
    return (1, 1 if sequence[0]=="A" else -1, 1 if sequence[1]=="B" else -1)


def mechanism_means(sequence, delta, interaction, theta=2., practice=3.):
    _, prior, device = second_period_row(sequence)
    first = 50 + theta*(sequence[0]=="B")
    second = 50 + theta*(sequence[1]=="B") + practice + prior*delta/2 + device*interaction/2
    return first, second


def identifiability(out):
    rows = []
    for seq in ("AB", "BA", "AA", "BB"):
        for label, delta, interaction in (("carryover", -4, 0), ("device_learning", 0, -4)):
            first, second = mechanism_means(seq, delta, interaction)
            rows.append(dict(sequence=seq, mechanism=label, delta=delta, interaction=interaction,
                             mean_period1=first, mean_period2=second))
    csv_rows(out/"equivalent-mechanisms.csv", rows)
    for sequences in (("AB","BA"), ("AB","BA","AA","BB")):
        matrix = np.array([second_period_row(s) for s in sequences])
        print("/".join(sequences), "rank", np.linalg.matrix_rank(matrix), "of 3",
              "contrast for alias direction", (matrix @ [0,1,-1]).tolist())


def correlation(out):
    rows = []
    for rho in (0., -.75, .75):
        d = Design(delta=1.3, error_corr=rho)
        result = summarize(period_means(d, 100000, 1808), d)
        g, se = result["mse_gap"], result["gap_mcse"]
        rows.append(dict(rho=rho, repetitions=result["repetitions"], seed=1808,
                         ab=d.ab, ba=d.ba, delta=d.delta,
                         critical_abs_delta=result["equal_mse_abs_delta"],
                         paired_mse=result["paired_mse"], first_mse=result["first_mse"],
                         paired_emp_mse=result["paired_emp_mse"], first_emp_mse=result["first_emp_mse"],
                         gap=g, mcse=se, gap_low_4se=g-4*se, gap_high_4se=g+4*se,
                         resolution="paired lower MSE" if g+4*se<0 else
                                    "first lower MSE" if g-4*se>0 else "unresolved"))
    csv_rows(out/"error-correlation.csv", rows)
    for r in rows:
        print(f'rho={r["rho"]:+.2f}  critical |delta|={r["critical_abs_delta"]:.5f}'
              f'  MSE gap={r["gap"]:+.6f} ± {4*r["mcse"]:.6f}  {r["resolution"]}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("diagnostics"))
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    identifiability(args.output)
    correlation(args.output)
