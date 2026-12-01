"""Finite-catalogue missing-mass experiment. Uses only Python's standard library."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import random
import statistics
import sys
import tempfile
from collections import Counter
from functools import lru_cache
from itertools import accumulate
from pathlib import Path

FAMILIES = ('uniform', 'head80', 'zipf11')
SIZES = (1, 8, 32, 128, 512)
METHODS = ('singleton', 'empirical', 'uniform_model')


@lru_cache(maxsize=24)
def population(family, support):
    if support < 1 or family not in FAMILIES:
        raise ValueError('choose a positive support and a listed family')
    if support == 1:
        return (1.0,)
    if family == 'uniform':
        return (1 / support,) * support
    if family == 'head80':
        return (.8,) + (.2 / (support - 1),) * (support - 1)
    weights = [rank ** -1.1 for rank in range(1, support + 1)]
    total = math.fsum(weights)
    return tuple(w / total for w in weights)


def estimates(counts):
    """Counts include zero entries for unseen members of the supplied catalogue."""
    if not counts or any(type(c) is not int or c < 0 for c in counts):
        raise ValueError('counts must be nonnegative integers, one per catalogue symbol')
    n = sum(counts)
    if not n:
        raise ValueError('at least one observation is required')
    return counts.count(1) / n, 0.0, counts.count(0) / len(counts)


@lru_cache(maxsize=24)
def cumulative_weights(family, support):
    return tuple(accumulate(population(family, support)))


def trial(master_seed, family, support, n, replicate, include_symbols=False):
    if n < 1 or replicate < 0:
        raise ValueError('sample size must be positive and replicate nonnegative')
    key = f'{master_seed}/{family}/{support}/{n}/{replicate}'.encode('ascii')
    stream_seed = int.from_bytes(hashlib.sha256(key).digest()[:8], 'big')
    rng = random.Random(stream_seed)
    weights = population(family, support)
    sampled = Counter(rng.choices(range(support), cum_weights=cumulative_weights(family, support), k=n))
    counts = [sampled[i] for i in range(support)]
    truth = math.fsum(p for i, p in enumerate(weights) if counts[i] == 0)
    row = dict(family=family, support=support, n=n, rep=replicate, stream_seed=stream_seed,
               distinct=len(sampled), f1=counts.count(1), truth=truth,
               **dict(zip(METHODS, estimates(counts))))
    if include_symbols:
        row['symbols'] = [dict(id=i, count=count, probability=weights[i])
                          for i, count in enumerate(counts)]
    return row


def average_ci(values):
    """Pointwise asymptotic MC interval for a replicate mean."""
    mean = statistics.fmean(values)
    se = statistics.stdev(values) / math.sqrt(len(values))
    return mean, mean - 1.96 * se, mean + 1.96 * se


def summarize(records):
    first = records[0]
    header = {k: first[k] for k in ('family', 'support', 'n')}
    header['reps'] = len(records)
    header['mean_truth'] = statistics.fmean(row['truth'] for row in records)
    metrics = []
    losses = {}
    for method in METHODS:
        errors = [row[method] - row['truth'] for row in records]
        losses[method] = [e * e for e in errors]
        metrics.append(dict(**header, method=method, bias=statistics.fmean(errors),
                            mae=statistics.fmean(map(abs, errors)), mse=statistics.fmean(losses[method])))
    contrasts = []
    for other in METHODS[1:]:
        paired = [a - b for a, b in zip(losses['singleton'], losses[other])]
        mean, lower, upper = average_ci(paired)
        contrasts.append(dict(**header, contrast=f'singleton_minus_{other}',
                              paired_mse_difference=mean, lower95=lower, upper95=upper))
    return metrics, contrasts


def write_csv(path, rows):
    if path.suffix == '.gz':
        # Strip path and time from the header so independent runs are byte-identical.
        with path.open('wb') as raw, gzip.GzipFile(fileobj=raw, filename='', mode='wb', mtime=0) as gz:
            with io.TextIOWrapper(gz, encoding='utf-8', newline='') as stream:
                emit_rows(stream, rows)
    else:
        with path.open('w', newline='', encoding='utf-8') as stream:
            emit_rows(stream, rows)


def emit_rows(stream, rows):
    writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)


def study(out, seed, reps, support, sizes):
    if reps < 2 or support < 1 or not sizes or min(sizes) < 1 or len(set(sizes)) != len(sizes):
        raise ValueError('choose at least two replicates, positive support and unique positive sizes')
    if out.exists():
        raise ValueError('choose a new output directory')
    out.parent.mkdir(parents=True, exist_ok=True)
    all_rows, scores, contrasts = [], [], []
    for family in FAMILIES:
        for n in sizes:
            rows = [trial(seed, family, support, n, i) for i in range(reps)]
            summary, paired = summarize(rows)
            all_rows.extend(rows)
            scores.extend(summary)
            contrasts.extend(paired)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / 'study'
        stage.mkdir()
        write_csv(stage / 'trials.csv.gz', all_rows)
        write_csv(stage / 'summary.csv', scores)
        write_csv(stage / 'paired.csv', contrasts)
        manifest = dict(seed=seed, replicates=reps, support=support, sizes=sizes,
                        families=FAMILIES, python=sys.version.split()[0], schema=1)
        (stage / 'run.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        stage.rename(out)
    return len(all_rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    estimate = sub.add_parser('estimate', help='estimate from counts, including zeroes for unseen catalogue members')
    estimate.add_argument('counts', nargs='+', type=int)
    replay = sub.add_parser('replay', help='reconstruct a simulated row and its oracle truth')
    replay.add_argument('--family', choices=FAMILIES, default='head80')
    replay.add_argument('--size', type=int, default=32)
    replay.add_argument('--rep', type=int, default=0)
    replay.add_argument('--symbols', action='store_true', help='include every symbol, count and generating probability')
    run = sub.add_parser('study', help='generate raw and aggregate outputs in a new directory')
    run.add_argument('out', type=Path)
    run.add_argument('--reps', type=int, default=512)
    run.add_argument('--sizes', nargs='+', type=int, default=SIZES)
    for p in (replay, run):
        p.add_argument('--support', type=int, default=64)
        p.add_argument('--seed', type=int, default=423832)
    args = parser.parse_args()
    try:
        if args.command == 'estimate':
            result = dict(zip(METHODS, estimates(args.counts)))
        elif args.command == 'replay':
            result = trial(args.seed, args.family, args.support, args.size, args.rep, args.symbols)
        else:
            total = study(args.out, args.seed, args.reps, args.support, args.sizes)
            result = {'output': str(args.out), 'paired_trials': total}
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as err:
        parser.error(str(err))


if __name__ == '__main__':
    main()
