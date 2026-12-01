"""Reproducible complete-frame inventory simulation. Slots, not wall time."""
import argparse
import csv
import json
import math
import platform
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

METHODS = ("fixed", "schoute", "vacancy", "oracle")
MAX_FRAME = 65536
MASK = (1 << 64) - 1


@dataclass(frozen=True)
class Observation:
    length: int
    empty: int
    singles: int
    collisions: int


def frame_for(estimate):
    """Nearest power of two by absolute distance; ties go upward."""
    low = 1 << (max(1, min(MAX_FRAME, int(estimate))).bit_length() - 1)
    return min(MAX_FRAME, 2 * low if estimate >= 1.5 * low else low)


def feedback(method, obs):
    """A reader can see these counts only. Estimate is remaining AFTER frame."""
    if method == "fixed":
        return obs.length, None
    if method == "schoute":
        estimate = 2.39 * obs.collisions
    elif method == "vacancy":
        if obs.empty == 0 or obs.length == 1:
            # Occupancy inversion is undefined; double on full saturation.
            estimate = max(2 * obs.length, 2 * obs.collisions)
        else:
            total = math.log(obs.empty / obs.length) / math.log1p(-1 / obs.length)
            estimate = max(2 * obs.collisions, total - obs.singles)
    else:
        raise ValueError("unknown feedback")
    return frame_for(estimate), estimate


def random_words(tags, seed, round_no):
    """Counter-addressed SplitMix64 permutation of tag ID; common prefix coupling."""
    salt = np.uint64((seed * 0xD2B74407B1CE6E93 + round_no * 0x9E3779B97F4A7C15) & MASK)
    v = tags.astype(np.uint64, copy=False) + salt
    v = (v ^ (v >> 30)) * np.uint64(0xBF58476D1CE4E5B9)
    v = (v ^ (v >> 27)) * np.uint64(0x94D049BB133111EB)
    return v ^ (v >> 31)


def classify(slots, length):
    counts = np.bincount(slots, minlength=length)
    empty, single = np.count_nonzero(counts == 0), np.count_nonzero(counts == 1)
    return Observation(length, int(empty), int(single), int(length - empty - single)), counts[slots] > 1


def simulate(population, seed, method, start=32, budget=4096, trace=False, fixed_after_first=None):
    if population < 0 or population > 1_000_000 or seed < 0 or seed > MASK:
        raise ValueError("population must be 0..1,000,000; seed must fit uint64")
    if method not in METHODS or budget < 1 or not 1 <= start <= MAX_FRAME or start & (start - 1):
        raise ValueError("choose a listed strategy, positive budget and power-of-two frame ≤65536")
    if fixed_after_first is not None and (
        method != "fixed" or not 1 <= fixed_after_first <= MAX_FRAME
        or fixed_after_first & (fixed_after_first - 1)
    ):
        raise ValueError("fixed-after-first requires fixed method and a positive power-of-two frame ≤65536")
    tags = np.arange(population, dtype=np.int64)
    length, used, rounds, done = start, 0, 0, False
    history = []
    while length <= budget - used:
        rounds += 1
        # High-order bits give nested frames; masking low-order bits would use a suffix.
        slots = (random_words(tags, seed, rounds) >> (64 - (length.bit_length()-1))).astype(np.int64)
        obs, surviving = classify(slots, length)
        before = len(tags)
        tags = tags[surviving]
        used += length
        done = obs.collisions == 0
        next_length, estimate = None, None
        if not done:
            if fixed_after_first is not None:
                next_length = fixed_after_first
            elif method == "oracle":
                estimate = len(tags)
                next_length = frame_for(estimate)
            else:
                next_length, estimate = feedback(method, obs)
        if trace:
            history.append(dict(round=rounds, **asdict(obs), before=before, remaining=len(tags),
                                slots_spent=used, next_frame=next_length, backlog_estimate=estimate,
                                estimate_error=None if estimate is None else estimate - len(tags)))
        if done:
            break
        length = next_length
    result = dict(population=population, seed=seed, method=method, completed=done,
                  rounds=rounds, spent=used, remaining=len(tags), cost=used if done else budget)
    return result, history


def interval(data):
    return np.percentile(data, [2.5, 97.5]).tolist()


def summarize(records, population, method, resamples):
    pair = [r for r in records if r["population"] == population and r["method"] == method]
    base = [r for r in records if r["population"] == population and r["method"] == "fixed"]
    assert [r["seed"] for r in pair] == [r["seed"] for r in base]
    a, b = (np.asarray([r["cost"] for r in group]) for group in (pair, base))
    reduction = 1 - a.mean()/b.mean()
    ci = interval(1 - a[resamples].mean(axis=1)/b[resamples].mean(axis=1))
    delta = a - b
    worst = int(np.argmax(delta))
    witness = (dict(seed=pair[worst]["seed"], cost=int(a[worst]), fixed_cost=int(b[worst]),
                    extra_slots=int(delta[worst])) if delta[worst] > 0 else None)
    return dict(population=population, method=method, runs=len(pair),
                wins=int(np.sum(delta < 0)), ties=int(np.sum(delta == 0)), losses=int(np.sum(delta > 0)),
                largest_loss=witness,
                completed=sum(r["completed"] for r in pair), mean_cost=float(a.mean()),
                mean_remaining=float(np.mean([r["remaining"] for r in pair])),
                reduction=float(reduction), paired_bootstrap95=ci)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def experiment(destination):
    destination.mkdir(parents=True, exist_ok=True)
    populations = (0, 1, 4, 16, 32, 64, 128, 512)
    records = [simulate(n, seed, method)[0] for n in populations for seed in range(128) for method in METHODS]
    resamples = np.random.Generator(np.random.PCG64(24031)).integers(0, 128, size=(4000, 128))
    groups = [summarize(records, n, method, resamples) for n in populations for method in METHODS]
    main = next(g for g in groups if g["population"] == 128 and g["method"] == "schoute")
    report = dict(design=dict(populations=populations, seeds="0..127", initial_frame=32,
                              budget=4096, paired_bootstrap_draws=4000, bootstrap_seed=24031,
                              cost="full frame on success; full budget on censoring",
                              numpy=np.__version__, python=platform.python_version()),
                  primary=main, supported=main["completed"]/128 >= .95 and main["reduction"] >= .20,
                  groups=groups)
    write_csv(destination/"runs.csv", records)
    (destination/"summary.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    example = [dict(result=result, frames=history) for method in METHODS
               for result, history in [simulate(128, 17, method, trace=True)]]
    (destination/"traces.json").write_text(json.dumps(example, indent=2)+"\n")
    print(json.dumps({k: report[k] for k in ("supported", "primary")}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    run = commands.add_parser("trace", help="one inventory, including timeout and feedback")
    run.add_argument("--population", type=int, required=True)
    run.add_argument("--seed", type=int, default=17)
    run.add_argument("--method", choices=METHODS, default="schoute")
    run.add_argument("--frame", type=int, default=32)
    run.add_argument("--budget", type=int, default=4096)
    run.add_argument("--fixed-after-first", type=int, help="fixed comparator length after the common first frame")
    job = commands.add_parser("experiment", help="run the preregistered study")
    job.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.command == "experiment":
        experiment(args.destination)
    else:
        try:
            result, history = simulate(args.population, args.seed, args.method, args.frame, args.budget, True, args.fixed_after_first)
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(dict(result=result, frames=history), indent=2))


if __name__ == "__main__":
    main()
