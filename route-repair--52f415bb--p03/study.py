"""Replay a trace, emit a seeded trace, or run the full paired study."""
import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
from pathlib import Path
from time import perf_counter_ns

from routes import Grid, LPA, astar, dijkstra, validate_path
from traces import CONDITIONS, make_trace


def timed(callback):
    before = perf_counter_ns()
    result = callback()
    return result, perf_counter_ns() - before


def replay(spec):
    grid = Grid(spec)
    planner, init_ns = timed(lambda: LPA(grid))
    no_h, ablation_init = timed(lambda: LPA(grid, heuristic=False))
    previous_path = []
    for step, event in enumerate([{'name':'initial', 'set':[]}] + spec['events']):
        touched = grid.apply(event['set'])
        truth = dijkstra(grid)
        validate_path(grid, truth)
        previous_edges = {tuple(sorted(pair)) for pair in zip(previous_path, previous_path[1:])}
        affected = len(grid.changed_edges & previous_edges)
        row = dict(step=step, event=event['name'], edits=len(grid.changed_edges), requested_edits=len(event['set']),
                   touched_prior_path=affected, cost=truth.cost)
        path = None
        for name, callback, setup_ns in (
            ('lpa', lambda: planner.run(touched), init_ns),
            ('astar', lambda: astar(grid), 0),
            ('large_g', lambda: astar(grid, high_g=True), 0),
            ('zero_h_lpa', lambda: no_h.run(touched), ablation_init)
        ):
            result, elapsed = timed(callback)
            validate_path(grid, result)
            if result.cost != truth.cost:
                raise AssertionError(f'step={step} {name}: {result.cost} vs oracle {truth.cost}')
            row[name + '_valid'] = result.valid_pops
            row[name + '_stale'] = result.stale_pops
            row[name + '_ns'] = elapsed + (setup_ns if not step else 0)
            if name == 'lpa':
                path = result.path
        previous_path = path
        yield row, path


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def digest(spec):
    payload = json.dumps(spec, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(payload).hexdigest()


def benchmark(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, paired = [], []
    for condition in CONDITIONS:
        seeds = range(6100,6120) if condition == 'primary' else range(7800,7804)
        for seed in seeds:
            spec = make_trace(condition, seed)
            trace = []
            try:
                for row, _ in replay(spec):
                    trace.append(dict(condition=condition, seed=seed, **row))
            except Exception as ex:
                raise RuntimeError(f'condition={condition} seed={seed} step={len(trace)}') from ex
            rows.extend(trace)
            data = dict(condition=condition, seed=seed, trace_sha256=digest(spec))
            for group, stream in [('edited', trace[1:]), ('including_initial', trace)]:
                for method in ('lpa', 'astar', 'large_g', 'zero_h_lpa'):
                    for measure in ('valid', 'stale', 'ns'):
                        field = method + '_' + measure
                        data[group + '_' + field] = sum(r[field] for r in stream)
                data[group + '_ratio'] = (data[group + '_lpa_valid'] /
                                           data[group + '_astar_valid'])
            paired.append(data)
    write_csv(out / 'steps.csv', rows)
    write_csv(out / 'seeds.csv', paired)
    summary = {'python': sys.version, 'platform':platform.platform(), 'conditions':{}}
    for condition in CONDITIONS:
        group = [r for r in paired if r['condition'] == condition]
        ratio = [r['edited_ratio'] for r in group]
        included = [r['including_initial_ratio'] for r in group]
        times = [r['edited_lpa_ns']/r['edited_astar_ns'] for r in group]
        summary['conditions'][condition] = dict(seeds=len(group), min_ratio=min(ratio),
            median_ratio=statistics.median(ratio), max_ratio=max(ratio),
            median_including_initial=statistics.median(included),
            descriptive_median_time_ratio=statistics.median(times))
    summary['checked_states'] = len(rows)
    primary = summary['conditions']['primary']
    summary['supported_within_registered_conditions'] = primary['median_ratio'] <= .5
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='cmd', required=True)
    run = commands.add_parser('replay', help='replay JSON input and print JSONL witnesses')
    run.add_argument('trace', type=Path)
    generate = commands.add_parser('generate', help='print the exact trace for a seed')
    generate.add_argument('condition', choices=CONDITIONS)
    generate.add_argument('seed', type=int)
    bench = commands.add_parser('benchmark', help='run the preregistered suite')
    bench.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == 'replay':
            for row, path in replay(json.loads(args.trace.read_text())):
                print(json.dumps(dict(**row, path=path)))
        elif args.cmd == 'generate':
            print(json.dumps(make_trace(args.condition, args.seed), separators=(',', ':')))
        else:
            print(json.dumps(benchmark(args.output), indent=2))
    except (ValueError, KeyError, TypeError, OSError) as ex:
        parser.exit(2, f'invalid trace or I/O: {ex}\n')


if __name__ == '__main__':
    main()
