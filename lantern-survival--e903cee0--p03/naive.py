"""Observed-failures-only and censor-as-event restricted mean baselines."""
import argparse
import csv
import json
import sys
from statistics import fmean


def read_observations(source):
    reader = csv.DictReader(source)
    if reader.fieldnames != ["time", "event"]:
        raise ValueError("expected CSV header time,event")
    sample = []
    for row in reader:
        if None in row or row["event"] not in ("0", "1"):
            raise ValueError(f"invalid event or extra column on line {reader.line_num}")
        try:
            time = int(row["time"])
        except (TypeError, ValueError):
            raise ValueError(f"invalid integer day on line {reader.line_num}") from None
        if time < 0:
            raise ValueError(f"negative day on line {reader.line_num}")
        sample.append((time, int(row["event"])))
    if not sample:
        raise ValueError("no observations")
    return sample


def baselines(sample, horizon):
    complete = [min(time, horizon) for time, event in sample if event]
    return {
        "complete_case": fmean(complete) if complete else None,
        "censor_as_event": fmean(min(time, horizon) for time, _ in sample),
    }


def run_cli(estimator):
    parser = argparse.ArgumentParser(description=estimator.__doc__)
    parser.add_argument("csv", help="CSV of time,event observations or - for stdin")
    parser.add_argument("--horizon", required=True, type=int, help="positive integer days")
    args = parser.parse_args()
    if args.horizon <= 0:
        parser.error("horizon must be positive")
    try:
        if args.csv == "-":
            sample = read_observations(sys.stdin)
        else:
            with open(args.csv, newline="", encoding="utf-8") as handle:
                sample = read_observations(handle)
        print(json.dumps(estimator(sample, args.horizon), indent=2, allow_nan=False))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    run_cli(baselines)
