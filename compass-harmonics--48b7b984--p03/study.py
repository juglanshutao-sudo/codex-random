"""Regenerate all design cells and the observed-table ledger (exact fractions)."""
import argparse
import csv
import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path

from compass import critical, null_tails, outcomes, powers, rayleigh


def run(design, dest):
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "grid.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow("n alpha h q E N W S D_cut A_cut D_size A_size approx_size D_power A_power approx_power D_minus_A".split())
        for n, a in product(design["n"], design["alpha"]):
            alpha = F(a)
            dt, at = null_tails(n)
            sizes = powers(n, alpha, (F(1,4),)*4)
            v = F(design["north_given_vertical"])
            for hs, qs in product(design["horizontal"], design["east_given_horizontal"]):
                h, q = F(hs), F(qs)
                probs = (h*q, (1-h)*v, h*(1-q), (1-h)*(1-v))
                rates = powers(n, alpha, probs)
                writer.writerow([n, alpha, h, q, *probs, critical(dt, alpha), critical(at, alpha),
                                 *sizes, *rates, rates[0] - rates[1]])
    n = 8
    dt, at = null_tails(n)
    with (dest / "tables-n8.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow("E N W S sequence_count D A D_tail A_tail approx_p D_reject A_reject".split())
        for counts, d, a, m in outcomes(n):
            writer.writerow([*counts, m, d, a, dt[d], at[a], rayleigh(n,d),
                             int(dt[d] <= F(1,20)), int(at[a] <= F(1,20))])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, default=Path(__file__).parent / "data/design.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(json.loads(args.design.read_text()), args.output)
