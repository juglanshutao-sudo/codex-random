"""Generate node-verdict evidence in a new directory. See PROTOCOL.md."""

import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path
import platform
import random
import statistics
import tempfile
from contextlib import ExitStack

from interpolate import FUNCTIONS, interpolate, layout, runge

DEGREES = (4, 8, 12, 16, 20, 24)
SEEDS = (11, 29, 73, 101, 137, 211, 307, 431)
EPSILON = 1e-8
NAMES = ("uniform", "lobatto")


def grid(intervals):
    return [(2 * i - intervals) / intervals for i in range(intervals + 1)]


def lebesgue(basis):
    return math.fsum(map(abs, basis))


def rademacher(seed, count):
    rng = random.Random(seed)
    return tuple(rng.choice((-1.0, 1.0)) for _ in range(count))


def header_writer(file, fields):
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(fields)
    return writer


def max_region(xs, errors, includes):
    return max(error for x, error in zip(xs, errors) if includes(x))


def run_case(name, degree, xs, fine_xs, outputs):
    nodes_out, points_out, cases_out, noise_out = outputs
    family = layout(name, degree)
    bases = [family.basis(x) for x in xs]
    lambdas = list(map(lebesgue, bases))
    peak = max(range(len(xs)), key=lambdas.__getitem__)
    fine_lambda, fine_x = max(((lebesgue(family.basis(x)), x) for x in fine_xs),
                              key=lambda item: item[0])
    signs = {"bias": (1.0,) * (degree + 1),
             "aligned": tuple(math.copysign(1, b) for b in bases[peak])}
    signs.update({str(s): rademacher(s, degree + 1) for s in SEEDS})
    y = {key: tuple(map(f, family.nodes)) for key, f in FUNCTIONS.items()}
    for i, x in enumerate(family.nodes):
        nodes_out.writerow([name, degree, i, x, family.weights[i],
                            *(vals[i] for vals in y.values()), *(v[i] for v in signs.values())])

    errors = {key: [] for key in FUNCTIONS}
    gains = {key: [] for key in signs}
    gaps = {key: 0.0 for key in signs}
    noisy = {key: tuple(val + EPSILON * s for val, s in zip(y["runge"], direction))
             for key, direction in signs.items()}
    for x, basis, lam in zip(xs, bases, lambdas):
        fitted = {key: interpolate(basis, values) for key, values in y.items()}
        err = {key: abs(fitted[key] - func(x)) for key, func in FUNCTIONS.items()}
        for key in err:
            errors[key].append(err[key])
        signed = {key: interpolate(basis, v) for key, v in signs.items()}
        for key, gain in signed.items():
            gains[key].append(abs(gain))
            # Direct subtraction includes binary64 perturbation and evaluation rounding.
            observed = interpolate(basis, noisy[key]) - fitted["runge"]
            gaps[key] = max(gaps[key], abs(observed - EPSILON * gain))
        points_out.writerow([name, degree, x, lam, *fitted.values(), *err.values(), *signed.values()])

    maxima = {key: max(series) for key, series in gains.items()}
    for key, series in gains.items():
        i = max(range(len(xs)), key=series.__getitem__)
        noise_out.writerow([name, degree, key, EPSILON, xs[i], maxima[key], gaps[key]])
    region_errors = {}
    for key, series in errors.items():
        edge = max_region(xs, series, lambda x: abs(x) >= 0.8)
        core = max_region(xs, series, lambda x: abs(x) <= 0.5)
        region_errors[key] = edge
        cases_out.writerow([name, degree, key, max(series), edge, core, xs[peak],
                            lambdas[peak], fine_x, fine_lambda,
                            statistics.median(maxima[str(seed)] for seed in SEEDS)])
    return {"edge": region_errors, "lambda": lambdas[peak], "fine": fine_lambda,
            "aligned_at_peak": abs(interpolate(bases[peak], signs["aligned"])),
            "bias": maxima["bias"]}


def evaluate(cases):
    def edge(name, degree):
        return cases[name, degree]["edge"]["runge"]

    uniform_ratio = edge("uniform", 24) / edge("uniform", 8)
    lobatto_ratio = edge("lobatto", 24) / edge("lobatto", 8)
    ratio = cases["uniform", 24]["lambda"] / cases["lobatto", 24]["lambda"]
    relative = {name: abs(cases[name, 24]["aligned_at_peak"] / cases[name, 24]["lambda"] - 1)
                for name in NAMES}
    bias = {name: cases[name, 24]["bias"] for name in NAMES}
    return {
        "H1": {"supported": uniform_ratio >= 8 and lobatto_ratio <= 0.25,
               "uniform_edge_ratio": uniform_ratio, "lobatto_edge_ratio": lobatto_ratio},
        "H2": {"supported": ratio >= 1000 and max(relative.values()) <= 1e-7,
               "lambda_ratio": ratio, "aligned_relative_error": relative},
        "H3": {"supported": all(abs(value - 1) < 1e-7 for value in bias.values()),
               "bias_gain": bias},
    }


def generate(out):
    xs, fine_xs = grid(2048), grid(8192)
    directions = ["bias", "aligned", *map(str, SEEDS)]
    cases = {}
    with ExitStack() as stack:
        def writer(filename, fields):
            f = stack.enter_context((out / filename).open("w", encoding="utf-8", newline=""))
            return header_writer(f, fields)

        nodes = writer("nodes.csv", ["layout", "degree", "index", "x", "weight",
                                     *FUNCTIONS, *directions])
        raw = stack.enter_context((out / "points.csv.gz").open("wb"))
        compressed = stack.enter_context(gzip.GzipFile(filename="", fileobj=raw, mode="wb",
                                                       compresslevel=6, mtime=0))
        f = stack.enter_context(io.TextIOWrapper(compressed, encoding="utf-8", newline=""))
        points = header_writer(f, ["layout", "degree", "x", "lebesgue",
                                   *[f"p_{k}" for k in FUNCTIONS],
                                   *[f"error_{k}" for k in FUNCTIONS],
                                   *[f"signed_gain_{k}" for k in directions]])
        summary = writer("summary.csv", ["layout", "degree", "function", "error_max", "error_edge",
                                         "error_core", "peak_x", "lambda", "fine_peak_x",
                                         "fine_lambda", "random_gain_median"])
        noise = writer("noise.csv", ["layout", "degree", "direction", "epsilon", "peak_x",
                                     "max_gain", "max_direct_subtraction_gap"])
        for degree in DEGREES:
            for name in NAMES:
                cases[name, degree] = run_case(name, degree, xs, fine_xs, (nodes, points, summary, noise))
    status = evaluate(cases)
    (out / "hypotheses.json").write_text(json.dumps(status, indent=2) + "\n")
    metadata = {"python": platform.python_version(), "implementation": platform.python_implementation(),
                "machine": platform.machine(), "grid_points": len(xs), "fine_grid_points": len(fine_xs),
                "degrees": DEGREES, "seeds": SEEDS, "epsilon": EPSILON}
    (out / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new evidence directory")
    out = parser.parse_args().output
    if out.exists():
        parser.error(f"output directory already exists: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        staging = Path(temp) / "results"
        staging.mkdir()
        status = generate(staging)
        staging.rename(out)
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    main()
