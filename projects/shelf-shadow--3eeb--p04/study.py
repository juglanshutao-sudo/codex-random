"""Paired Monte Carlo study. Truth enters only after each observable-only fit."""
from contextlib import ExitStack
import csv
import gzip
import io
import json
import math
from pathlib import Path
import platform
import statistics

import numpy as np
import scipy

from shelf import estimate


def cases(seed, days, repetition):
    streams = np.random.SeedSequence([seed, repetition]).spawn(4)
    rng, low, high, traffic = map(np.random.default_rng, streams)
    demand = rng.poisson(8, days)
    for cap in (5, 8):
        yield f"poisson_c{cap}", demand, np.full(days, cap)
    yield "binomial_c8", low.binomial(10, 0.8, days), np.full(days, 8)
    yield "negbin_c8", high.negative_binomial(2, 0.2, days), np.full(days, 8)
    busy = traffic.integers(0, 2, days).astype(bool)
    demand = traffic.poisson(np.where(busy, 12, 4))
    stock = np.where(busy, 3, 12)
    yield "mixture_linked", demand, stock
    yield "mixture_permuted", demand, traffic.permutation(stock)


def measure(case, rep, demand, stock, sales):
    fit = estimate(zip(sales, stock))
    # The registered study columns measure the two point estimators only.
    fit.pop("realized_lost_bounds_per_day")
    fit.pop("poisson_rate_interval")
    true_loss = float(np.mean(demand - sales))
    row = dict(case=case, repeat=rep, true_rate=8, true_loss=true_loss, **fit)
    for name, target, baseline, model in (
        ("rate", 8, fit["mean_sales"], fit["poisson_rate"]),
        ("loss", true_loss, 0.0, fit["poisson_lost_per_day"]),
    ):
        row[f"{name}_baseline_ae"] = abs(baseline - target)
        row[f"{name}_model_ae"] = abs(model - target) if model is not None else None
        row[f"{name}_gain"] = abs(baseline - target) - abs(model - target) if model is not None else None
    return row


def summarize(rows):
    valid = [r for r in rows if r["poisson_rate"] is not None]
    out = {"attempted": len(rows), "finite": len(valid)}
    for target in ("rate", "loss"):
        gains = [r[f"{target}_gain"] for r in valid]
        if not gains:
            out[target] = None
            continue
        mean = statistics.mean(gains)
        err = 1.96 * statistics.stdev(gains) / math.sqrt(len(gains)) if len(gains) > 1 else None
        out[target] = dict(baseline_mae=statistics.mean(r[f"{target}_baseline_ae"] for r in valid),
                           model_mae=statistics.mean(r[f"{target}_model_ae"] for r in valid),
                           paired_gain=mean, mc95=[mean - err, mean + err] if err is not None else None)
    return out


def run(output, seed, days, repeats):
    if seed < 0 or days < 1 or repeats < 2:
        raise ValueError("require seed >= 0, days >= 1, repeats >= 2")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("study output directory must be empty")
    rows = []
    with ExitStack() as stack:
        binary = stack.enter_context((output / "days.csv.gz").open("wb"))
        compressed = stack.enter_context(gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0))
        day_file = stack.enter_context(io.TextIOWrapper(compressed, encoding="ascii", newline=""))
        writer = csv.writer(day_file, lineterminator="\n")
        writer.writerow(["case", "repeat", "day", "demand", "stock", "sales"])
        for rep in range(repeats):
            for case, demand, stock in cases(seed, days, rep):
                sales = np.minimum(demand, stock)
                rows.append(measure(case, rep, demand, stock, sales))
                writer.writerows((case, rep, day, d, c, y)
                                 for day, (d, c, y) in enumerate(zip(demand, stock, sales), 1))
    with (output / "replicates.csv").open("w", newline="", encoding="ascii") as file:
        repeats_writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        repeats_writer.writeheader()
        repeats_writer.writerows(rows)
    summaries = {case: summarize([r for r in rows if r["case"] == case])
                 for case in sorted({r["case"] for r in rows})}
    met = all(summaries[case]["finite"] == repeats and summaries[case][target]["mc95"][0] > 0
              for case in ("poisson_c5", "poisson_c8") for target in ("rate", "loss"))
    report = dict(seed=seed, days=days, repeats=repeats, protocol="S1",
                  reference_settings=(seed, days, repeats) == (473916, 240, 160),
                  primary_thresholds_met=met, cases=summaries, python=platform.python_version(),
                  numpy=np.__version__, scipy=scipy.__version__)
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
