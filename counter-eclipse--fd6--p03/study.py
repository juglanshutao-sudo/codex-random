"""Fixed design, seed-level results, tabulation and paired bootstrap."""
import csv
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
import gzip
import io
import json
import math
from pathlib import Path
import random
import statistics

from counter import branch, dual, exposure, roots, seed_for, single

HIGH = roots(.5 * math.exp(-.5))[1]
METHODS = ("open", "dual", "filtered")


@dataclass(frozen=True)
class Case:
    group: str
    x: float
    duration: float = 1000
    open_fraction: float = .5
    nominal: float = .35
    actual: float = .35
    model: str = "prolongable"
    seeds: int = 384


def cases():
    for x in (.5, HIGH):
        yield Case("primary", x)
    for x in (.03, .5, 1., HIGH, 4., 8.):
        for duration in (100, 1000):
            for a in (.15, .35, .70):
                yield Case("sweep", x, duration=duration, nominal=a, actual=a, seeds=80)
    for x in (.15, HIGH, 6.):
        for f in (.25, .75):
            yield Case("allocation", x, duration=300, open_fraction=f, seeds=80)
    for x in (.5, HIGH, 6.):
        yield Case("model", x, model="nonprolongable", seeds=128)
        for actual in (.315, .385):
            yield Case("calibration", x, actual=actual, seeds=128)


def trial_seeds(x, index):
    return (seed_for("CE1", x.hex(), index, "open"),
            seed_for("CE1", x.hex(), index, "filter"))


def trial(case, index):
    args = dict(tau=1., duration=case.duration, model=case.model)
    t1 = case.open_fraction * case.duration
    t2 = case.duration - t1
    # Reuse same-condition prefixes across policies; independent physical arms.
    s1, s2 = trial_seeds(case.x, index)
    n1, k1 = exposure(case.x, prefix=t1, seed=s1, **args)
    n2, k2 = exposure(case.x * case.actual, prefix=t2, seed=s2, **args)
    row = dict(group=case.group, x=case.x, duration=case.duration,
               open_fraction=case.open_fraction, nominal=case.nominal,
               actual=case.actual, model=case.model, seed_index=index,
               open_seed=s1, filter_seed=s2, open_full=n1, filtered_full=n2,
               open_part=k1, filtered_part=k2)
    estimates = (single(n1, case.duration), dual(k1, t1, k2, t2, a=case.nominal),
                 single(n2, case.duration, a=case.nominal))
    for method, estimate in zip(METHODS, estimates):
        row[method + "_status"] = estimate.status
        row[method + "_rate"] = estimate.rate
        if method != "dual":
            row[method + "_nroots"] = len(estimate.solutions)
            row[method + "_upper"] = estimate.solutions[-1] if estimate.solutions else None
    return row


def quantile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    pos = fraction * (len(values) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def correct(row, method):
    value = row[method + "_rate"]
    return int(value is not None and branch(value) == branch(row["x"]))


def summary(rows):
    result = []
    for method in METHODS:
        x = rows[0]["x"]
        valid = [r for r in rows if r[method + "_status"] == "ok"]
        statuses = Counter(r[method + "_status"] for r in rows)
        errors = [abs(r[method + "_rate"] / x - 1) for r in valid]
        ncorrect = sum(correct(r, method) for r in valid) if x != 1 else None
        nwrong = len(valid) - ncorrect if x != 1 else None
        meta = {k: rows[0][k] for k in ("group", "x", "duration", "open_fraction", "nominal", "actual", "model")}
        result.append(dict(**meta, method=method, n=len(rows), valid=len(valid),
                           correct=ncorrect, wrong=nwrong, rejected=len(rows)-len(valid),
                           median_are=quantile(errors, .5), p90_are=quantile(errors, .9),
                           statuses=json.dumps(statuses, sort_keys=True)))
    return result


def contrasts(primary):
    blocks = defaultdict(list)
    for row in primary:
        blocks[row["seed_index"]].append(row)
    result = {}
    for baseline in ("open", "filtered"):
        d = [statistics.mean(correct(r, "dual") - correct(r, baseline) for r in rows)
             for rows in blocks.values()]
        rng = random.Random(28175)
        boot = [sum(rng.choices(d, k=len(d))) / len(d) for _ in range(4096)]
        result[baseline] = dict(blocks=len(d), delta=statistics.mean(d),
                                percentile_95=[quantile(boot, .025), quantile(boot, .975)],
                                block_difference_counts=dict(sorted(Counter(d).items())))
    return result


@contextmanager
def stable_gzip(path):
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as text:
                yield text


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    primary, metrics = [], []
    writer = None
    trial_count = 0
    with stable_gzip(directory / "trials.csv.gz") as text:
        for case in cases():
            rows = [trial(case, index) for index in range(case.seeds)]
            if writer is None:
                writer = csv.DictWriter(text, list(rows[0]), lineterminator="\n")
                writer.writeheader()
            writer.writerows(rows)
            trial_count += len(rows)
            if case.group == "primary":
                primary.extend(rows)
            metrics.extend(summary(rows))
    write_csv(directory / "summary.csv", metrics)
    pairs = contrasts(primary)
    (directory / "paired.json").write_text(json.dumps(pairs, indent=2) + "\n")
    return dict(trials=trial_count, cells=len(metrics) // len(METHODS), paired=pairs)
