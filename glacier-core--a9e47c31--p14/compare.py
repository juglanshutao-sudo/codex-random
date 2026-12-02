"""Compare one deposited annual layer under several compaction-rate assumptions."""
import argparse
import csv
from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path
import sys

from core import write_rows
from firn import read_history, simulate


@dataclass(frozen=True)
class Comparison:
    rate_multiplier: float
    year: int
    layer_top_m: float
    layer_base_m: float
    layer_mass_kg_m2: float
    layer_density_kg_m3: float
    column_base_m: float
    column_mass_kg_m2: float


def compare(history, year, factors):
    if not any(r.year == year and r.mass > 0 for r in history):
        raise ValueError(f"no deposited layer for year {year}")
    results = []
    for factor in factors:
        if not (isfinite(factor) and factor >= 0):
            raise ValueError("rate multipliers must be finite and nonnegative")
        scenario = [replace(r, k_per_year=r.k_per_year*factor) for r in history]
        if not all(isfinite(r.k_per_year) for r in scenario):
            raise ValueError("scaled rate exceeds numeric range")
        budgets, layers = simulate(scenario)
        marker = next(l for l in layers if l.year == year)
        results.append(Comparison(factor, year, marker.top_m, marker.base_m,
                                  marker.mass_kg_m2, marker.density_kg_m3,
                                  layers[-1].base_m, budgets[-1].column_mass_kg_m2))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path, help="same annual CSV as core.py")
    parser.add_argument("year", type=int, help="a deposition year to track")
    parser.add_argument("--scale", nargs="+", type=float, default=[0.0, 0.5, 1.0, 2.0],
                        help="nonnegative multipliers on all years’ k (default: 0 0.5 1 2)")
    args = parser.parse_args()
    try:
        write_rows(sys.stdout, compare(read_history(args.history), args.year, args.scale))
    except (OSError, csv.Error, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
