"""Estimate Maxwell arm moduli from hold stress after a linear loading ramp."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np


def attenuation(duration, taus):
    """Fraction of each branch's step amplitude surviving a linear ramp."""
    taus = np.asarray(taus, dtype=float)
    if taus.shape != (2,) or not np.all(np.isfinite(taus)) or not 0 < taus[0] < taus[1]:
        raise ValueError("taus must be finite, positive and in fast, slow order")
    if not math.isfinite(duration) or duration < 0:
        raise ValueError("duration must be finite and nonnegative")
    ratio = duration / taus
    # The short-ramp limit includes exact zero and positive values rounded to zero.
    return np.divide(-np.expm1(-ratio), ratio, out=np.ones(2), where=ratio != 0)


def design(times, duration, taus):
    factors = attenuation(duration, taus)
    if not np.all(np.isfinite(times)) or np.any(times < 0):
        raise ValueError("hold times must be finite and nonnegative")
    return np.column_stack((np.ones(len(times)), factors * np.exp(-times[:, None] / taus)))


def solve(matrix, observations):
    """Return rows (equilibrium, fast, slow); observations are time-major."""
    if len(matrix) < 3 or not np.all(np.isfinite(observations)):
        raise ValueError("need at least three finite stress observations")
    moduli, _, rank, _ = np.linalg.lstsq(matrix, observations, rcond=None)
    if rank != 3:
        raise ValueError("design has insufficient numerical rank for three moduli")
    return moduli


def load_hold(path, strain):
    if not math.isfinite(strain) or strain <= 0:
        raise ValueError("strain must be a positive finite fraction")
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        table = csv.reader(handle, strict=True)
        header = [name.strip().casefold() for name in next(table, [])]
        if "" in header:
            raise ValueError("empty column name in CSV header")
        if len(set(header)) != len(header):
            raise ValueError("duplicate column name in CSV header")
        if not {"hold_s", "stress_pa"} <= set(header):
            raise ValueError("CSV needs the columns hold_s,stress_pa")
        if set(header) & {"stress", "stress_kpa", "stress_mpa", "stress_gpa"}:
            raise ValueError("ambiguous stress column: provide one stress channel in Pa")
        time_index, stress_index = header.index("hold_s"), header.index("stress_pa")
        times, stress = [], []
        for row in table:
            if not row:  # Ignore blank lines; preserve numbering for diagnostics.
                continue
            if len(row) != len(header):
                raise ValueError(f"field count differs from header on CSV row {table.line_num}")
            try:
                time_s, stress_pa = float(row[time_index]), float(row[stress_index])
            except ValueError as err:
                raise ValueError(f"invalid numeric value on CSV row {table.line_num}") from err
            if not math.isfinite(time_s) or not math.isfinite(stress_pa):
                raise ValueError(f"non-finite observation on CSV row {table.line_num}")
            times.append(time_s)
            stress.append(stress_pa)
    return np.array(times), np.array(stress) / 1e6 / strain


def fit(times, observed, duration, taus, strain):
    result = {"n": len(times), "duration_s": duration, "taus_s": list(taus),
              "strain": strain, "modulus_order": ["equilibrium", "fast", "slow"],
              "ramp_attenuation": attenuation(duration, taus).tolist()}
    for method, candidate_duration in [("step", 0.0), ("ramp", duration)]:
        matrix = design(times, candidate_duration, taus)
        moduli = solve(matrix, observed)
        residual = observed - matrix @ moduli
        result[method] = {
            "moduli_mpa": moduli.tolist(),
            "rmse_pa": float(np.sqrt(np.mean(residual**2)) * strain * 1e6),
        }
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    f = commands.add_parser("fit", help="fit both models to a hold-segment CSV")
    f.add_argument("csv", type=Path, help="input columns hold_s,stress_pa")
    f.add_argument("--strain", type=float, required=True, help="final strain as a fraction")
    f.add_argument("--duration", type=float, required=True, help="reported ramp duration in seconds")
    f.add_argument("--taus", type=float, nargs=2, metavar=("FAST", "SLOW"), required=True,
                   help="known relaxation times in seconds")
    args = cli.parse_args()
    try:
        times, observed = load_hold(args.csv, args.strain)
        result = fit(times, observed, args.duration, args.taus, args.strain)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, csv.Error, ValueError, np.linalg.LinAlgError) as err:
        cli.error(str(err))


if __name__ == "__main__":
    main()
