"""A reproducible finite-support missing-mass experiment. Python 3.10+."""
import argparse
import csv
import hashlib
import math
import random
import statistics
from bisect import bisect_right
from collections import Counter
from itertools import accumulate
from pathlib import Path

FAMILIES = ("uniform", "head-half", "zipf", "staircase")
METHODS = ("zero", "good_turing", "block_gt", "holdout")
DEFAULT_SEED = 32401
DEFAULT_HOLDOUT = 128


def weights_for(family):
    if family == "uniform":
        return (1,) * 256
    if family == "head-half":
        return (255,) + (1,) * 255
    if family == "zipf":
        return tuple(65536 // rank for rank in range(1, 257))
    if family == "staircase":
        return tuple(2 ** (15 - index // 16) for index in range(256))
    raise ValueError(f"unknown family {family!r}")


def rng_for(seed, family, n, block, replicate, stream):
    key = f"{seed}/{family}/{n}/{block}/{replicate}/{stream}".encode()
    return random.Random(int.from_bytes(hashlib.sha256(key).digest(), "big"))


def draw(cumulative, count, rng):
    # Integer tickets sample exactly in proportion to the integer weights.
    return [bisect_right(cumulative, rng.randrange(cumulative[-1]))
            for _ in range(count)]


def observe(weights, blocks, block_size, holdout):
    """blocks contains one label per known complete independent block."""
    counts = Counter(blocks)
    total_weight = sum(weights)
    unseen_weight = sum(w for label, w in enumerate(weights) if label not in counts)
    block_singletons = sum(v == 1 for v in counts.values())
    singletons = sum(v * block_size == 1 for v in counts.values())
    novel = sum(label not in counts for label in holdout)
    return dict(seen=len(counts), singleton_labels=singletons,
                singleton_blocks=block_singletons, holdout_n=len(holdout),
                holdout_novel=novel, unseen_weight=unseen_weight, total_weight=total_weight)


def estimates(row):
    n, block = row["n"], row["block"]
    return dict(zero=0, good_turing=row["singleton_labels"] / n,
                block_gt=row["singleton_blocks"] / (n // block),
                holdout=row["holdout_novel"] / row["holdout_n"])


def trial(seed, family, n, block, replicate, m, weights, cumulative):
    if n < 1 or block < 1 or n % block or m < 1:
        raise ValueError("n and holdout must be positive; block must divide n")
    blocks = draw(cumulative, n // block, rng_for(seed, family, n, block, replicate, "train"))
    holdout = draw(cumulative, m, rng_for(seed, family, n, block, replicate, "holdout"))
    return dict(seed=seed, family=family, n=n, block=block, replicate=replicate,
                **observe(weights, blocks, block, holdout))


def analytic(weights, blocks):
    """E[M] and E[G]-E[M] for a sample of independent block labels."""
    total = sum(weights)
    p = [weight / total for weight in weights]
    return (math.fsum(x * (1 - x) ** blocks for x in p),
            math.fsum(x*x * (1 - x) ** (blocks - 1) for x in p))


def summary(rows, weights):
    first = rows[0]
    family, n, b = (first[name] for name in ("family", "n", "block"))
    truths = [r["unseen_weight"] / r["total_weight"] for r in rows]
    truth_mean, iid_bias = analytic(weights, n // b)
    for method in METHODS:
        errors = [estimates(r)[method] - t for r, t in zip(rows, truths)]
        bias = statistics.mean(errors)
        mcse = statistics.stdev(errors) / math.sqrt(len(rows))
        expected_bias = dict(zero=-truth_mean, holdout=0.0, block_gt=iid_bias,
                             good_turing=iid_bias if b == 1 else -truth_mean)[method]
        yield dict(family=family, n=n, block=b, method=method, reps=len(rows),
                   mean_truth=statistics.mean(truths), expected_truth=truth_mean,
                   bias=bias, expected_bias=expected_bias, bias_mcse=mcse,
                   mae=statistics.mean(map(abs, errors)),
                   rmse=math.sqrt(statistics.mean(x*x for x in errors)))


def checks(rows, stats):
    common = {k: rows[0][k] for k in ("family", "n", "block")}
    by_method = {s["method"]: s for s in stats}
    if common["block"] == 1:
        gt = by_method["good_turing"]
        delta = abs(gt["bias"] - gt["expected_bias"])
        limit = 4 * gt["bias_mcse"] + .001
        yield dict(**common, hypothesis="H1_bias_discrepancy", value=delta,
                   operator="<=", threshold=limit, passed=delta <= limit)
    else:
        maximum = max(estimates(row)["good_turing"] for row in rows)
        yield dict(**common, hypothesis="H2_max_naive_gt", value=maximum,
                   operator="==", threshold=0, passed=maximum == 0)
        paired = by_method["block_gt"]["mae"] - by_method["good_turing"]["mae"]
        yield dict(**common, hypothesis="H2_repaired_minus_naive_mae", value=paired,
                   operator="<", threshold=0, passed=paired < 0)
    outsider = by_method["holdout"]
    delta = abs(outsider["bias"])
    limit = 4 * outsider["bias_mcse"] + .001
    yield dict(**common, hypothesis="H3_absolute_holdout_bias", value=delta,
               operator="<=", threshold=limit, passed=delta <= limit)


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(args):
    if args.reps < 2:
        raise ValueError("at least two repetitions are needed for MC standard errors")
    rows, summaries, decisions = [], [], []
    for family in FAMILIES:
        weights = weights_for(family)
        cumulative = tuple(accumulate(weights))
        for n in (128, 512):
            for b in (1, 4):
                group = [trial(args.seed, family, n, b, i, DEFAULT_HOLDOUT, weights, cumulative)
                         for i in range(args.reps)]
                stats = list(summary(group, weights))
                rows.extend(group)
                summaries.extend(stats)
                decisions.extend(checks(group, stats))
    args.out.mkdir(parents=True, exist_ok=True)
    for filename, records in (("trials.csv", rows), ("conditions.csv", summaries),
                              ("decisions.csv", decisions)):
        write_table(args.out / filename, records)
    passed = sum(d["passed"] for d in decisions)
    print(f"{len(rows)} trials, {len(summaries)} condition-method rows; "
          f"{passed}/{len(decisions)} preregistered checks passed")
    # Hypothesis failures are valid research results and remain in decisions.csv.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    batch = sub.add_parser("run", help="run the registered experimental matrix")
    batch.add_argument("--out", type=Path, required=True)
    batch.add_argument("--reps", type=int, default=512)
    batch.add_argument("--seed", type=int, default=DEFAULT_SEED)
    single = sub.add_parser("sample", help="inspect a single reproducible trial")
    single.add_argument("--family", choices=FAMILIES, default="uniform")
    for name, default in (("n", 128), ("block", 4), ("holdout", DEFAULT_HOLDOUT),
                          ("seed", DEFAULT_SEED), ("replicate", 0)):
        single.add_argument("--" + name, type=int, default=default)
    args = parser.parse_args()
    try:
        if args.command == "run":
            run(args)
        else:
            w = weights_for(args.family)
            row = trial(args.seed, args.family, args.n, args.block, args.replicate,
                        args.holdout, w, tuple(accumulate(w)))
            for k, v in row.items():
                print(f"{k} = {v}")
            print(f"truth = {row['unseen_weight']}/{row['total_weight']}")
            for k, v in estimates(row).items():
                print(f"{k} = {v:.6f}")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
