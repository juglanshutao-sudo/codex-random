"""Recommend the next feasible observation, or inspect the current model comparison."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from observatory import fit_pair, forecast, rank_slots, winner


def read_columns(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or not set(columns).issubset(reader.fieldnames):
            raise ValueError(f"{path} requires CSV columns {', '.join(columns)}")
        rows = []
        for i, row in enumerate(reader, 2):
            try:
                rows.append([float(row[key]) for key in columns])
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{path}, line {i}: expected numeric {', '.join(columns)}") from exc
    if not rows:
        raise ValueError(f"{path} has no data rows")
    return np.asarray(rows).T


def run(history, frequencies, slots=None):
    t, y, sigma = read_columns(history, ("time", "value", "sigma"))
    fits = fit_pair(t, y, sigma, frequencies)
    index = winner(fits)
    output = {"history_count": len(t), "frequency_unit": "cycles per input time unit",
              "preferred_frequency": None if index is None else fits[index].frequency,
              "models": [{"frequency": m.frequency, "chi2": m.chi2, "residual_dof": len(t)-3,
                          "condition_number": m.condition_number} for m in fits]}
    if slots is None:
        return output
    future, error = read_columns(slots, ("time", "sigma"))
    if np.any(future <= np.max(t)):
        raise ValueError("every candidate slot must be later than the last history time")
    mu1, v1, mu2, v2, score = forecast(fits, future, error)
    ranked, status = rank_slots(future, score)
    output["timing_status"] = status
    output["recommended_time"] = float(future[ranked[0]])
    output["ranked_slots"] = [
        {"time": float(future[i]), "sigma": float(error[i]), "score": float(score[i]),
         "model_means": [float(mu1[i]), float(mu2[i])],
         "model_mean_se": [float(np.sqrt(v1[i])), float(np.sqrt(v2[i]))]}
        for i in ranked]
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path, help="CSV with time,value,sigma")
    parser.add_argument("--slots", type=Path, help="future CSV with time,sigma (omit to compare only)")
    parser.add_argument("--frequencies", type=float, nargs=2, required=True, metavar=("F1", "F2"))
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.history, args.frequencies, args.slots), indent=2, allow_nan=False))
    except (OSError, ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
        parser.exit(2, f"plan: {exc}\n")


if __name__ == "__main__":
    main()
