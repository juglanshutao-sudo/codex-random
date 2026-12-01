"""Run the frozen reliability experiment into a new directory."""
import argparse
import csv
import gzip
import io
import math
import statistics as st
import tempfile
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

from clocks import BEARING_RATE, SCENARIOS, curve, exact, seed_for, simulate

HORIZONS = (1, 2, 3, 5)
FLEETS = 512
SIZE = 320
Z = st.NormalDist().inv_cdf(1 - 0.05 / 8)
FIELDS = ("scenario", "replicate", "seed", "horizon", "n", "at_risk", "aj",
          "aj_other", "survival", "one_minus_km", "truth", "net_truth")


@contextmanager
def csv_output(path, header):
    if path.suffix == ".gz":
        with path.open("wb") as binary, gzip.GzipFile(fileobj=binary, filename="", mode="wb",
                                                       compresslevel=6, mtime=0) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(header)
                yield writer
    else:
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(header)
            yield writer


def interval(values):
    mean = st.fmean(values)
    width = Z * st.stdev(values) / math.sqrt(len(values))
    return mean, mean - width, mean + width


def classify(lo, hi, lower, upper):
    if lo > lower and (upper is None or hi < upper):
        return "supported"
    if hi < lower or (upper is not None and lo > upper):
        return "contradicted"
    return "inconclusive"


def generate(directory):
    groups = defaultdict(list)
    with csv_output(directory / "observations.csv.gz",
                    ("scenario", "replicate", "unit", "time", "cause")) as obs, \
         csv_output(directory / "fleets.csv", FIELDS) as fleets:
        for scenario, (controller, _) in SCENARIOS.items():
            for replicate in range(FLEETS):
                seed = seed_for(scenario, replicate)
                data = simulate(scenario, seed, SIZE)
                obs.writerows((scenario, replicate, unit, t, c) for unit, (t, c) in enumerate(data))
                fit = curve(data)
                if fit.size != SIZE:
                    raise ValueError("incorrect fleet size")
                for h in HORIZONS:
                    p = fit.at(h)
                    vals = (scenario, replicate, seed, h, SIZE, *p,
                            exact(BEARING_RATE, controller, h), exact(BEARING_RATE, 0, h))
                    fleets.writerow(vals)
                    groups[scenario, h].append(dict(zip(FIELDS, vals, strict=True)))
    return groups


def write_analysis(groups, directory):
    descriptive = ("scenario", "horizon", "fleets", "supported", "risk_mean", "risk_min",
                   "aj_bias", "aj_mae", "aj_rmse", "km_bias", "km_mae", "km_rmse",
                   "paired_mae_gain", "km_bias_vs_net")
    requests = (("H1", "strong", "aj_bias", -.01, .01),
                ("H2", "strong", "mae_gain", .04, None),
                ("H3", "weak", "estimate_gap", -.01, .01),
                ("H4", "staggered", "aj_bias", -.015, .015))
    endpoints = {}
    unsupported = []
    with csv_output(directory / "summary.csv", descriptive) as out:
        for scenario in SCENARIOS:
            for horizon in HORIZONS:
                rows = groups[scenario, horizon]
                if len(rows) != FLEETS or {r["replicate"] for r in rows} != set(range(FLEETS)):
                    raise ValueError("missing or duplicated fleet")
                good = [r for r in rows if r["aj"] is not None and r["one_minus_km"] is not None]
                for row in rows:
                    if row["aj"] is None or row["one_minus_km"] is None:
                        unsupported.append((scenario, row["replicate"], horizon))
                a = [r["aj"] - r["truth"] for r in good]
                k = [r["one_minus_km"] - r["truth"] for r in good]
                if not all(math.isfinite(x) for x in a + k):
                    raise ValueError("nonfinite estimate")
                gains = [abs(y) - abs(x) for x,y in zip(a, k)]
                gaps = [y - x for x,y in zip(a, k)]
                risk = [r["at_risk"] for r in rows]
                line = [scenario, horizon, len(rows), len(good), st.mean(risk), min(risk)]
                metrics = []
                if good:
                    for errors in (a, k):
                        metrics.extend((st.fmean(errors), st.fmean(map(abs, errors)),
                                        math.sqrt(st.fmean(e*e for e in errors))))
                    metrics.extend((st.fmean(gains), st.fmean(r["one_minus_km"] - r["net_truth"]
                                                             for r in good)))
                out.writerow(line + (metrics or [None]*8))
                if horizon == 5 and len(good) == FLEETS:
                    endpoints[scenario] = dict(aj_bias=a, mae_gain=gains, estimate_gap=gaps)
    with csv_output(directory / "unsupported.csv", ("scenario", "replicate", "horizon")) as out:
        out.writerows(unsupported)
    with csv_output(directory / "decisions.csv", ("id", "scenario", "quantity", "mean", "lower",
             "upper", "margin_low", "margin_high", "decision")) as out:
        for name, scenario, metric, low, high in requests:
            if scenario not in endpoints:
                out.writerow((name, scenario, metric, None, None, None, low, high, "invalid"))
                continue
            mean, lo, hi = interval(endpoints[scenario][metric])
            out.writerow((name, scenario, metric, mean, lo, hi, low, high, classify(lo, hi, low, high)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new destination directory")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("destination already exists")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temporary:
        result = Path(temporary) / "run"
        result.mkdir()
        write_analysis(generate(result), result)
        result.rename(args.output)
    print((args.output / "decisions.csv").read_text(), end="")


if __name__ == "__main__":
    main()
