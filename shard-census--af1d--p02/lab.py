"""Reproduce the registered experiment or inspect the transfer ledger for your shards."""
from itertools import product
import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

from census import compare, evaluate, validate


def workload(fanout, common_percent):
    shared = 256 * common_percent // 100
    return [list(range(shared)) + list(range(256 + s * 256, 256 + s * 256 + 256 - shared))
            for s in range(fanout)]


def experiment():
    rows = []
    for shards in (2, 8, 32):
        for common in (0, 50, 95, 100):
            groups = workload(shards, common)
            for seed in range(8):
                prepared = evaluate(groups, 64, seed)
                for page in (2, 8, 32):
                    rows.append(dict(shards=shards, common_percent=common, seed=seed,
                                     page=page, k=64, **compare(prepared, 64, page)))
    return rows


def summarize(rows):
    expected = set(product((2, 8, 32), (0, 50, 95, 100), range(8), (2, 8, 32), (64,)))
    identities = {(r['shards'], r['common_percent'], r['seed'], r['page'], r['k']) for r in rows}
    if len(rows) != len(expected) or identities != expected:
        raise ValueError('registered grid needs each of the 288 conditions exactly once')
    primary = [r for r in rows if r['page'] == 8 and r['shards'] in (8, 32)
               and r['common_percent'] in (0, 50)]
    savings = statistics.median(r['saved_fraction'] for r in primary)
    cells = []
    for common in (0, 50, 95, 100):
        for fanout in (2, 8, 32):
            cell = [r for r in rows if r['page'] == 8 and r['shards'] == fanout
                    and r['common_percent'] == common]
            cells.append(dict(common_percent=common, shards=fanout,
                              median_saved=statistics.median(r['saved_fraction'] for r in cell),
                              median_paged_requests=statistics.median(r['paged_requests'] for r in cell)))
    cost_sensitivity = []
    for overhead in (0, 100, 512, 1024, 2048):
        charged_savings = []
        for row in primary:
            eager = row['eager_bytes'] + overhead * row['eager_requests']
            paged = row['paged_bytes'] + overhead * row['paged_requests']
            charged_savings.append((eager - paged) / eager)
        cost_sensitivity.append(dict(bytes_per_request=overhead,
                                     median_saved=statistics.median(charged_savings),
                                     losing_conditions=sum(s < 0 for s in charged_savings)))
    return dict(primary_request_cost_sensitivity=cost_sensitivity, trials=len(rows), matches=sum(r['oracle_match'] for r in rows),
                primary_trials=len(primary), primary_median_saved=savings,
                threshold=0.50, supported=savings >= .5 and all(r['oracle_match'] for r in rows),
                page8_cells=cells)


def write_json(value):
    print(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    trial = commands.add_parser('compare', help='compare on a JSON array of shard arrays')
    trial.add_argument('input', type=Path)
    trial.add_argument('--k', type=int, default=64)
    trial.add_argument('--seed', type=int, default=0)
    trial.add_argument('--page', type=int, default=8)
    trial.add_argument('--trace', action='store_true')
    sweep = commands.add_parser('sweep', help='run registered grid and print JSON summary')
    sweep.add_argument('--csv', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'compare':
            validate(args.k, args.page, args.seed)
            shards = json.loads(args.input.read_text(encoding='utf8'))
            if not isinstance(shards, list) or any(not isinstance(s, list) for s in shards):
                raise ValueError('input must be a JSON array of shard arrays')
            if any(type(item) not in (int, str) for s in shards for item in s):
                raise ValueError('IDs must be integers or strings')
            write_json(compare(evaluate(shards, args.k, args.seed), args.k, args.page, args.trace))
        else:
            rows = experiment()
            with args.csv.open('w', encoding='utf8', newline='') as out:
                writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
            write_json(summarize(rows))
    except (ValueError, OSError) as error:
        parser.exit(2, f'{parser.prog}: {error}\n')


if __name__ == '__main__':
    main()
