"""Measure route stretch on samples of two spanning-tree families."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import random
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from grid import bfs_tree, build, graph_route, route, tree_edges, wilson

BASE = Path(__file__).resolve().parent
SAMPLERS = {'wilson': wilson, 'bfs': bfs_tree}


def q95(values):
    ordered = sorted(values)
    return ordered[(95 * len(ordered) + 99) // 100 - 1]


def seed_for(master, case, method, rep):
    key = json.dumps([master, case, method, rep], separators=(',', ':')).encode()
    return int.from_bytes(hashlib.sha256(key).digest()[:8], 'big')


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + '\n',
                    encoding='utf-8')


def validate(config):
    if not isinstance(config, dict) or config.keys() != {'seed', 'trials', 'cases'}:
        raise ValueError('study requires seed, trials, and cases')
    if type(config['seed']) is not int:
        raise ValueError('seed must be an integer')
    if type(config['trials']) is not int or config['trials'] < 1:
        raise ValueError('trials must be a positive integer')
    if not isinstance(config['cases'], list) or not config['cases']:
        raise ValueError('cases must be a nonempty list')
    prepared = [(spec, build(spec)) for spec in config['cases']]
    names = [spec['name'] for spec, _ in prepared]
    if len(set(names)) != len(names):
        raise ValueError('case names must be unique')
    return prepared


def witness(spec, graph, group, path, base_distance, rep, seed):
    direct = graph_route(graph, path[0], path[-1])
    width = spec['width']

    def coordinates(route_ids):
        return [[p % width, p // width] for p in route_ids]

    return {
        'group': group, 'rep': rep, 'seed': seed,
        'tree_distance': len(path) - 1, 'graph_distance': base_distance,
        'stretch': (len(path) - 1) / base_distance,
        'graph_route_xy': coordinates(direct), 'tree_route_xy': coordinates(path),
    }


def run_case(spec, data, master, count, raw, trials):
    graph, root, edges, queries = data
    name = spec['name']
    result = {'vertices': len(graph), 'edges': len(edges), 'component_sizes': [len(graph)],
              'queries_per_trial': dict(Counter(group for group, *_ in queries)), 'families': {}}
    tails = {}
    for method, sample in SAMPLERS.items():
        masks = set()
        worst = {}
        p95s = []
        strata = defaultdict(Counter)
        for rep in range(count):
            seed = seed_for(master, name, method, rep)
            parent = sample(graph, root, random.Random(seed))
            chosen = tree_edges(parent, graph, root)
            mask = format(sum(1 << i for i, e in enumerate(edges) if e in chosen), 'x')
            masks.add(mask)
            distances = defaultdict(list)
            for group, u, v, baseline in queries:
                path = route(parent, u, v)
                dist = len(path) - 1
                stretch = dist / baseline
                if dist < baseline or (method == 'bfs' and group == 'root' and dist != baseline):
                    raise RuntimeError('shortest-distance control failed')
                raw.writerow([name, method, rep, group, u, v, baseline, dist])
                distances[group].append(stretch)
                strata[group, baseline][dist] += 1
                if group not in worst or stretch > worst[group]['stretch']:
                    worst[group] = witness(spec, graph, group, path, baseline, rep, seed)
            edge = distances['edge']
            tail = q95(edge)
            p95s.append(tail)
            trials.writerow([name, method, rep, seed, mask, len(chosen), sum(edge) / len(edge),
                             tail, max(edge), max(distances['root'])])
        tails[method] = p95s
        result['families'][method] = {
            'distinct_trees': len(masks), 'median_edge_p95': median(p95s),
            'edge_p95_counts': dict(sorted(Counter(p95s).items())),
            'worst_by_stretch': worst,
            'strata': [
                {'group': group, 'graph_distance': d,
                 'tree_distance_counts': dict(sorted(freq.items()))}
                for (group, d), freq in sorted(strata.items())
            ],
        }
    deltas = [a - b for a, b in zip(tails['wilson'], tails['bfs'])]
    result['comparison'] = {
        'difference_of_medians_wilson_minus_bfs': median(tails['wilson']) - median(tails['bfs']),
        'paired_replicates_wilson_lower_tied_higher': [
            sum(d < 0 for d in deltas), sum(d == 0 for d in deltas), sum(d > 0 for d in deltas)
        ],
    }
    return result


def run(config, out):
    prepared = validate(config)
    if out.exists():
        raise ValueError(f'output path already exists: {out} (choose a new directory)')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='.tree-stretch-') as scratch:
        stage = Path(scratch) / 'results'
        stage.mkdir()
        with (stage / 'trials.csv').open('w', newline='', encoding='utf-8') as trial_file, \
             (stage / 'routes.csv.gz').open('wb') as payload, \
             gzip.GzipFile(filename='', fileobj=payload, mode='wb', mtime=0) as compressed, \
             io.TextIOWrapper(compressed, encoding='utf-8', newline='') as text:
            trials = csv.writer(trial_file, lineterminator='\n')
            raw = csv.writer(text, lineterminator='\n')
            trials.writerow('case method rep seed tree_mask tree_edges edge_mean edge_p95 edge_max root_max'.split())
            raw.writerow('case method rep group u v graph_distance tree_distance'.split())
            result = {spec['name']: run_case(spec, data, config['seed'], config['trials'], raw, trials)
                      for spec, data in prepared}
        write_json(stage / 'summary.json', result)
        write_json(stage / 'config.json', config)
        os.rename(stage, out)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--config', type=Path, default=BASE / 'examples' / 'study.json',
                     help='study JSON (default: bundled two-grid, 60-replicate experiment)')
    cli.add_argument('--out', required=True, type=Path, help='new directory for raw routes, trees, and summaries')
    args = cli.parse_args()
    try:
        result = run(json.loads(args.config.read_text(encoding='utf-8')), args.out)
    except (ValueError, OSError) as error:
        cli.exit(2, f'error: {error}\n')
    print('case                    Wilson median p95    BFS median p95')
    for name, data in result.items():
        families = data['families']
        print(f"{name:24}{families['wilson']['median_edge_p95']:>15g}{families['bfs']['median_edge_p95']:>18g}")
    print(f'Wrote {args.out}')


if __name__ == '__main__':
    main()
