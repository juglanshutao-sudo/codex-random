"""Replay the frozen primary study using portable comparisons for binary64 fits."""
import argparse
import csv
import gzip
import hashlib
import json
from math import isclose, isfinite
from numbers import Real
from pathlib import Path
import sys
from evaluation import backtest
from model import Model, fit, forecast
from series import read_series

ABS_TOL = 1e-8
REL_TOL = 1e-10
DATA_HASH = "7d9e4f95e4fe0ad5e193e47bc77747bcd86c67b106fe4f3ea50612163e8dd060"


def compare(expected, actual, path="result"):
    """Return maximum absolute float difference; reject structural/integer differences."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or actual.keys() != expected.keys():
            raise ValueError(f"{path}: fields differ")
        return max((compare(x, actual[k], f"{path}.{k}") for k,x in expected.items()), default=0)
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            raise ValueError(f"{path}: row count differs")
        return max((compare(x, y, f"{path}[{i}]") for i,(x,y) in enumerate(zip(expected,actual))), default=0)
    if path.endswith(".weekly") and expected != actual:
        raise ValueError(f"{path}: weekly persistence differs")
    if isinstance(expected,float):
        if (not isinstance(actual,Real) or isinstance(actual,bool) or not isfinite(actual) or not isfinite(expected)
                or not isclose(expected, actual, rel_tol=REL_TOL, abs_tol=ABS_TOL)):
            raise ValueError(f"{path}: expected {expected}, got {actual}")
        return abs(actual-expected)
    if type(expected) != type(actual) or expected != actual:
        raise ValueError(f"{path}: expected {expected!r}, got {actual!r}")
    return 0


def recorded_rows(path):
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            row["lead"] = int(row["lead"])
            row["forecast"] = float(row["forecast"])
            row["weekly"] = float(row["weekly"])
            if "actual" in row:
                row["actual"] = int(row["actual"]) if row["actual"] else None
            yield row


def verify(evidence):
    data = Path(__file__).resolve().parent/"data/hourly.csv.gz"
    with gzip.open(data,"rb") as f:
        if hashlib.sha256(f.read()).hexdigest() != DATA_HASH:
            raise ValueError("bundled input checksum differs")
    series = read_series(data)
    expected_model = Model.load(evidence/"model.json")
    fresh = fit(series.start,series.values)
    compare(expected_model.last.isoformat(),fresh.last.isoformat(),"model.last")
    compare(expected_model.fit_rows,fresh.fit_rows,"model.fit_rows")
    if not (expected_model.history==fresh.history).all():
        raise ValueError("stored model history differs")
    model_delta = compare(forecast(expected_model,170),forecast(fresh,170),"model forecast")
    issued = compare(list(recorded_rows(evidence/"next-day.csv")),forecast(fresh,24),"issued")
    rows,summary = backtest(series,16,509,24)
    # JSON object keys are strings, including integer forecast leads.
    summary = json.loads(json.dumps(summary, allow_nan=False))
    stats = compare(json.loads((evidence/"backtest/summary.json").read_text()),summary,"summary")
    raw = compare(list(recorded_rows(evidence/"backtest/predictions.csv")),rows,"predictions")
    return dict(issued_24h_max_delta=issued, fitted_170h_max_delta=model_delta,
                holdout_384_rows_max_delta=raw, summary_max_delta=stats,
                absolute_tolerance=ABS_TOL, relative_tolerance=REL_TOL)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",type=Path,default=Path(__file__).resolve().parent/"evidence")
    try:
        print(json.dumps(verify(p.parse_args().evidence),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError) as error:
        sys.exit(f"verification failed: {error}")
