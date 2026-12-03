"""Paired Monte Carlo experiment. All generated observations are synthetic."""
import csv
import gzip
import io
import json
import math
import random
import statistics
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from braid import contrast_weights, dot, schedule

TRUE_CONTRAST = 1.5
RECORD_KEY = ["k", "design", "risk", "repeat"]
GROUP_KEY = ["k", "design", "risk", "carry", "model"]


def random_inputs(seed, k, repeat):
    # Independent named streams. Both designs and all risks share these same draws.
    streams = [random.Random(f"{seed}/{k}/{repeat}/{part}")
               for part in ("subject", "survival", "error")]
    subject, survival, error = streams
    return [(subject.gauss(0, 1), [survival.random() for _ in range(k-1)],
             [error.gauss(0, 1) for _ in range(k)]) for _ in range(2*k)]


def simulate(rows, inputs, risk, record_key, raw):
    k = len(rows[0])
    cells, means, increments, errors = [], [], [], []
    for subject, (row, (intercept, uniforms, noise)) in enumerate(zip(rows, inputs, strict=True)):
        observed = True
        for period, current in enumerate(row):
            previous = row[period-1] if period else -1
            mean = intercept + .2*period + TRUE_CONTRAST*current/(k-1)
            extra = float(previous == k-1)
            values = [""] * 3
            if observed:
                cells.append((subject, period, current, previous))
                means.append(mean)
                increments.append(extra)
                errors.append(noise[period])
                values = [mean, mean+noise[period], mean+extra+noise[period]]
            raw.writerow([*record_key, subject+1, period+1, current, previous if period else "",
                          int(observed), *values])
            if period < k-1 and uniforms[period] < risk:
                observed = False
    return cells, means, increments, errors


def describe(samples, attempts):
    if not samples:
        return [attempts, 0, attempts, "", "", "", ""]
    conditional, errors = zip(*samples)
    n = len(samples)
    mcse = statistics.stdev(errors)/math.sqrt(n) if n > 1 else ""
    return [attempts, n, attempts-n, statistics.mean(conditional), statistics.mean(errors),
            math.sqrt(statistics.mean(e*e for e in errors)), mcse]


def write_experiment(folder, repeats, risks, seed):
    groups = defaultdict(list)
    with ExitStack() as stack:
        def writer(name, header):
            handle = stack.enter_context((folder/name).open("w", encoding="utf-8", newline=""))
            out = csv.writer(handle, lineterminator="\n")
            out.writerow(header)
            return out

        compressed = stack.enter_context((folder/"observations.csv.gz").open("wb"))
        zipped = stack.enter_context(gzip.GzipFile(filename="", mode="wb", fileobj=compressed, mtime=0))
        stream = stack.enter_context(io.TextIOWrapper(zipped, encoding="utf-8", newline=""))
        raw = csv.writer(stream, lineterminator="\n")
        raw.writerow([*RECORD_KEY, "subject", "period", "current", "previous", "observed",
                      "mean_zero", "y_zero", "y_spike"])
        estimates = writer("estimates.csv", [*RECORD_KEY, "carry", "model", "n_obs", "estimable",
                                              "conditional_bias", "estimate", "error", "noise_sd"])
        for k in (4, 5):
            for design in ("cyclic", "williams"):
                block = schedule(k, design)
                rows = block * (2*k//len(block))
                for repeat in range(repeats):
                    inputs = random_inputs(seed, k, repeat)
                    for risk in risks:
                        key = [k, design, risk, repeat]
                        cells, means, extra, errors = simulate(rows, inputs, risk, key, raw)
                        for model in ("omitted", "adjusted"):
                            weights = contrast_weights(cells, k, model == "adjusted")
                            if weights is not None:
                                base = dot(weights, means)
                                spike = dot(weights, extra)
                                noise = dot(weights, errors)
                                noise_sd = math.sqrt(dot(weights, weights))
                            for carry in ("zero", "spike"):
                                samples = groups[(k, design, risk, carry, model)]
                                metrics = [""] * 4
                                if weights is not None:
                                    expected = base + (spike if carry == "spike" else 0)
                                    bias = expected - TRUE_CONTRAST
                                    error = bias + noise
                                    metrics = [bias, expected + noise, error, noise_sd]
                                    samples.append((bias, error))
                                estimates.writerow([*key, carry, model, len(cells),
                                                    int(weights is not None), *metrics])
        summary = writer("summary.csv", [*GROUP_KEY, "attempts", "estimable", "unidentified",
                                         "mean_conditional_bias", "mean_error", "rmse", "bias_mcse"])
        for key in sorted(groups):
            summary.writerow([*key, *describe(groups[key], repeats)])
    config = {"repeats": repeats, "risks": risks, "seed": seed, "k": [4, 5], "subjects": "2*k",
              "true_last_minus_first": TRUE_CONTRAST, "noise_sd": 1.0,
              "carry": {"zero": "all zero", "spike": "last label +1, others 0"}}
    (folder/"config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


def run_study(out, repeats, risks, seed):
    out = Path(out)
    if repeats < 1 or not risks or len(set(risks)) != len(risks) or any(not 0 <= r <= 1 for r in risks):
        raise ValueError("use at least one repeat and distinct dropout risks in [0,1]")
    out.mkdir(parents=True, exist_ok=False)
    # Reserve the destination exclusively. Only publish a complete run's config last.
    with TemporaryDirectory(dir=out) as stage:
        stage = Path(stage)
        write_experiment(stage, repeats, risks, seed)
        for file in sorted(stage.iterdir(), key=lambda p: p.name == "config.json"):
            file.rename(out/file.name)
