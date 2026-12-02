"""Clock Orchard: an offline paired-timestamp experiment. All input times are seconds."""

import argparse
import csv
import gzip
import io
import json
import math
import random
import tempfile
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from statistics import mean, median, median_low, quantiles

RATE = 1.000040
OFFSET_S = 0.125
JITTER_S = 0.00025
DELAY_S = 0.050
CONDITIONS = {"clean": 0, "sparse": 8, "majority": 24}
ANCHORS = tuple(range(0, 400, 10))
QUERIES = tuple(range(5, 400, 10))
SEEDS = range(64)


def truth(a):
    return RATE * a + OFFSET_S


@dataclass(frozen=True)
class Line:
    x_origin: float
    y_origin: float
    slope: float

    def predict(self, x):
        return self.y_origin + self.slope * (x - self.x_origin)


def fit(points, method):
    if len(points) < 2 or not all(math.isfinite(v) for p in points for v in p):
        raise ValueError("provide at least two finite timestamp pairs")
    if len({x for x, _ in points}) < 2:
        raise ValueError("need at least two distinct clock A timestamps")
    if method == "ols":
        xm = mean(x for x, _ in points)
        ym = mean(y for _, y in points)
        covariance = math.fsum((x - xm) * (y - ym) for x, y in points)
        variance = math.fsum((x - xm) ** 2 for x, _ in points)
        line = Line(xm, ym, covariance / variance)
    elif method == "ts":
        # Subtract each pair directly. A shared outlier origin can erase all inlier differences.
        slope = median((v - y) / (u - x) for (x, y), (u, v) in combinations(points, 2)
                       if u != x)
        x0 = median_low(x for x, _ in points)
        y0 = median_low(y for _, y in points)
        offset = median((y - y0) - slope * (x - x0) for x, y in points)
        line = Line(x0, y0 + offset, slope)
    else:
        raise ValueError("method must be ols or ts")
    if not all(math.isfinite(v) for v in (line.y_origin, line.slope)):
        raise ValueError("timestamps exceed the numerical range")
    return line


def simulate(seed):
    rng = random.Random(seed)
    noise = [rng.gauss(0.0, JITTER_S) for _ in ANCHORS]
    order = list(range(len(ANCHORS)))
    rng.shuffle(order)
    for condition, count in CONDITIONS.items():
        delayed = set(order[:count])
        rows = [(a, truth(a) + noise[i] + DELAY_S * (i in delayed), i in delayed)
                for i, a in enumerate(ANCHORS)]
        yield condition, rows


def error_metrics(line):
    mae = 1000 * mean(abs(line.predict(a) - truth(a)) for a in QUERIES)
    return {"mae_ms": mae, "offset_error_ms": 1000 * (line.predict(0) - OFFSET_S),
            "skew_ppm": 1e6 * (line.slope - 1)}


def table(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(trials):
    groups = {}
    for condition in CONDITIONS:
        for method in ("ols", "ts"):
            sample = [row for row in trials if row["condition"] == condition and row["method"] == method]
            values = [row["mae_ms"] for row in sample]
            percentiles = quantiles(values, n=20, method="inclusive")
            groups[f"{condition}/{method}"] = {
                "median_mae_ms": median(values), "p05_mae_ms": percentiles[0],
                "p95_mae_ms": percentiles[-1],
                "median_offset_error_ms": median(row["offset_error_ms"] for row in sample),
                "median_skew_ppm": median(row["skew_ppm"] for row in sample)}
    sparse = {(r["seed"], r["method"]): r["mae_ms"] for r in trials if r["condition"] == "sparse"}
    ratios = [sparse[s, "ts"] / sparse[s, "ols"] for s in SEEDS]
    ratio, wins = median(ratios), sum(r < 1 for r in ratios)
    return {"trials_per_condition": len(SEEDS), "groups": groups,
            "sparse_median_paired_ratio": ratio, "sparse_ts_wins": wins,
            "hypotheses": {"H1": ratio < 0.25 and wins >= 58,
                           "H2": groups["majority/ts"]["median_mae_ms"] > 20,
                           "H3": groups["clean/ols"]["median_mae_ms"] < 0.2}}


def experiment(out):
    out = Path(out)
    if out.exists():
        raise ValueError("choose a fresh output directory")
    trials = []
    with tempfile.TemporaryDirectory(dir=out.parent) as work:
        staged = Path(work) / "results"
        staged.mkdir()
        with (staged / "anchors.csv.gz").open("wb") as binary:
            with gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as zipped:
                with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as file:
                    writer = csv.writer(file, lineterminator="\n")
                    writer.writerow(["seed", "condition", "a_s", "observed_b_s", "delayed"])
                    for seed in SEEDS:
                        for condition, anchors in simulate(seed):
                            writer.writerows((seed, condition, a, b, int(d)) for a, b, d in anchors)
                            points = [(a, b) for a, b, _ in anchors]
                            for method in ("ols", "ts"):
                                line = fit(points, method)
                                trials.append(dict(seed=seed, condition=condition, method=method,
                                                   slope=line.slope, b_at_zero_s=line.predict(0),
                                                   **error_metrics(line)))
        table(staged / "queries.csv", ["a_s", "true_b_s"],
              ({"a_s": a, "true_b_s": truth(a)} for a in QUERIES))
        table(staged / "trials.csv", list(trials[0]), trials)
        result = summarize(trials)
        (staged / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        staged.rename(out)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    bench = sub.add_parser("experiment", help="run the preregistered synthetic experiment")
    bench.add_argument("out", type=Path, help="new output directory under an existing parent")
    single = sub.add_parser("fit", help="fit paired elapsed times from a CSV and convert a query")
    single.add_argument("anchors", type=Path, help="CSV with a_s and observed_b_s columns")
    single.add_argument("--method", required=True, choices=("ts", "ols"))
    single.add_argument("--query-s", required=True, type=float)
    args = parser.parse_args()
    try:
        if args.command == "experiment":
            result = experiment(args.out)
        else:
            if not math.isfinite(args.query_s):
                raise ValueError("query must be finite")
            with args.anchors.open(newline="", encoding="utf-8-sig") as file:
                reader = csv.DictReader(file)
                if not {"a_s", "observed_b_s"} <= set(reader.fieldnames or []):
                    raise ValueError("expected CSV columns a_s and observed_b_s")
                points = [(float(r["a_s"]), float(r["observed_b_s"])) for r in reader]
            line = fit(points, args.method)
            result = {"method": args.method, "pairs": len(points), "slope": line.slope,
                      "a_query_s": args.query_s, "predicted_b_s": line.predict(args.query_s)}
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, ArithmeticError, OSError, TypeError, csv.Error) as exc:
        parser.exit(2, f"clock-orchard: {exc}\n")


if __name__ == "__main__":
    main()
