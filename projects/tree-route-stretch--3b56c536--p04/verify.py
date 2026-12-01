"""Replay the two-grid study and independently audit its published route records."""
import csv
import gzip
import json
import random
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict, deque
from pathlib import Path
from statistics import median

import probe
from grid import build, tree_edges, wilson

HERE = Path(__file__).resolve().parent
DATA = HERE / 'evidence' / 'study'


def read(filename):
    return json.loads(filename.read_text(encoding='utf-8'))


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def oracle_graph(spec):
    width, height = spec['width'], spec['height']
    blocked = {tuple(p) for p in spec['blocked']}
    verts = {y * width + x for y in range(height) for x in range(width) if (x, y) not in blocked}
    edges = []
    for v in sorted(verts):
        if v % width + 1 < width and v + 1 in verts:
            edges.append((v, v + 1))
        if v + width in verts:
            edges.append((v, v + width))
    return verts, sorted(edges)


def adjacency(vertices, edges):
    result = {u: [] for u in vertices}
    for u, v in edges:
        result[u].append(v)
        result[v].append(u)
    return result


def distances(graph, u):
    levels = {u: 0}
    todo = deque([u])
    while todo:
        v = todo.popleft()
        for neighbor in graph[v]:
            if neighbor not in levels:
                levels[neighbor] = levels[v] + 1
                todo.append(neighbor)
    return levels


def oracle_audit():
    config = read(DATA / 'config.json')
    summary = read(DATA / 'summary.json')
    with (DATA / 'trials.csv').open() as f:
        trials = list(csv.DictReader(f))
    raws = defaultdict(list)
    with gzip.open(DATA / 'routes.csv.gz', 'rt') as f:
        for row in csv.DictReader(f):
            raws[row['case'], row['method'], int(row['rep'])].append(row)
    n_routes = 0
    for spec in config['cases']:
        case = spec['name']
        verts, edges = oracle_graph(spec)
        original = adjacency(verts, edges)
        width = spec['width']

        def vid(xy):
            return xy[0] + width * xy[1]

        root = vid(spec['root'])
        expected = {('edge', a, b) for a, b in edges}
        expected.update(('root', root, b) for b in verts if b != root)
        for raw_pair in spec['pairs']:
            a, b = sorted(map(vid, raw_pair))
            expected.add(('terminal', a, b))
        base = {u: distances(original, u) for u in verts}
        for method in ('wilson', 'bfs'):
            rows = [r for r in trials if r['case'] == case and r['method'] == method]
            check([int(r['rep']) for r in rows] == list(range(config['trials'])), 'replicate coverage')
            family = summary[case]['families'][method]
            tails = []
            maxima = defaultdict(float)
            strata = defaultdict(Counter)
            check(len({r['tree_mask'] for r in rows}) == family['distinct_trees'], 'tree diversity')
            witnesses = family['worst_by_stretch']
            for r in rows:
                rep = int(r['rep'])
                mask = int(r['tree_mask'], 16)
                check(mask >> len(edges) == 0, 'bad mask index')
                chosen = [e for idx, e in enumerate(edges) if mask & (1 << idx)]
                check(len(chosen) == int(r['tree_edges']) == len(verts) - 1, 'tree edge count')
                tree = adjacency(verts, chosen)
                levels = {u: distances(tree, u) for u in verts}
                check(len(levels[root]) == len(verts), 'disconnected tree record')
                observed = set()
                edge_distances = []
                root_stretches = []
                for row in raws.pop((case, method, rep)):
                    group = row['group']
                    u, v = int(row['u']), int(row['v'])
                    gd, td = base[u][v], levels[u][v]
                    check((gd, td) == (int(row['graph_distance']), int(row['tree_distance'])),
                          f'raw route disagrees with independent BFS: {case}, {method}, {rep}, {u}, {v}')
                    check((group, u, v) not in observed, 'repeated pair')
                    observed.add((group, u, v))
                    maxima[group] = max(maxima[group], td / gd)
                    strata[group, gd][td] += 1
                    if group == 'edge':
                        edge_distances.append(td)
                    if group == 'root':
                        root_stretches.append(td / gd)
                        if method == 'bfs':
                            check(gd == td, 'BFS root invariant')
                check(observed == expected, 'endpoint mismatch')
                n_routes += len(observed)
                tail = sorted(edge_distances)[len(edge_distances) - len(edge_distances) // 20 - 1]
                check(tail == float(r['edge_p95']), 'replicate p95')
                check(max(edge_distances) == float(r['edge_max']), 'replicate maximum')
                check(sum(edge_distances) / len(edge_distances) == float(r['edge_mean']), 'replicate mean')
                check(max(root_stretches) == float(r['root_max']), 'root maximum')
                tails.append(tail)
                for group, w in witnesses.items():
                    if w['rep'] == rep:
                        gp, tp = [list(map(vid, w[key])) for key in ('graph_route_xy', 'tree_route_xy')]
                        check((group, gp[0], gp[-1]) in observed and gp[0] == tp[0] and gp[-1] == tp[-1],
                              'witness endpoints')
                        for graph, path, table in ((original, gp, base), (tree, tp, levels)):
                            check(all(b in graph[a] for a, b in zip(path, path[1:])), 'witness walk')
                            check(len(path) == table[path[0]][path[-1]] + 1, 'witness length')
                        check(w['seed'] == int(r['seed']) and len(tp) - 1 == w['tree_distance']
                              and len(gp) - 1 == w['graph_distance'], 'witness metadata')
            check(maxima == {k: v['stretch'] for k, v in witnesses.items()}, 'witness extremality')
            check(median(tails) == family['median_edge_p95'], 'published replicate median')
            check(strata == {(s['group'], s['graph_distance']):
                             Counter({int(k): v for k, v in s['tree_distance_counts'].items()})
                             for s in family['strata']}, 'stratified distribution')
    check(not raws, 'unexpected raw replicate')
    return len(trials), n_routes


def cli(config, directory):
    return subprocess.run([sys.executable, '-B', str(HERE / 'study.py'), '--config', str(config),
                           '--out', str(directory)], capture_output=True, text=True)


def replay_and_errors():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        output = tmp / 'study'
        run = cli(HERE / 'examples' / 'study.json', output)
        check(run.returncode == 0, run.stderr)
        check({p.name for p in output.iterdir()} == {p.name for p in DATA.iterdir()}, 'file set')
        for p in DATA.iterdir():
            check(p.read_bytes() == (output / p.name).read_bytes(), f'replay mismatch in {p.name}')
        run = cli(HERE / 'examples' / 'study.json', output)
        check(run.returncode == 2 and 'already exists' in run.stderr, 'existing output protected')
        template = {'name': 'narrow', 'root': [0, 1], 'width': 1, 'height': 4, 'pairs': [[[0, 0], [0, 3]]]}
        path = tmp / 'input.json'
        path.write_text(json.dumps({'seed': 0, 'trials': 3, 'cases': [template]}))
        run = cli(path, tmp / 'line')
        check(run.returncode == 0, run.stderr)
        for f in read(tmp / 'line' / 'summary.json')['narrow']['families'].values():
            check(f['distinct_trees'] == 1 and f['median_edge_p95'] == 1, 'tree input control')
        for edits, issue in [({'blocked': [[0, 2]]}, 'component sizes [2, 1]'),
                             ({'blocked': [[0, 1]]}, 'root is blocked'),
                             ({'pairs': [[[0, 1], [0, 1]]]}, 'distinct'),
                             ({'pairs': [[[0, 1], [4, 2]]]}, 'outside')]:
            path.write_text(json.dumps({'seed': 0, 'trials': 1, 'cases': [template | edits]}))
            run = cli(path, tmp / 'bad')
            check(run.returncode == 2 and issue in run.stderr and not (tmp / 'bad').exists(), issue)


def cycle_oracle():
    p = probe.run()
    check(p == read(HERE / 'evidence' / 'probe.json'), 'V0 replay')
    graph, root, edges, _ = build({'name': 'cycle', 'width': 2, 'height': 2, 'root': [0, 0]})
    counts = Counter()
    for seed in range(p['draws']):
        tree = tree_edges(wilson(graph, root, random.Random(seed)), graph, root)
        missing, = set(edges) - tree
        counts['%d-%d' % missing] += 1
    check(counts == p['counts_by_omitted_edge'], 'last-exit sampler disagrees with erasure probe')
    check(max(abs(n / p['draws'] - 0.25) for n in counts.values()) < 0.04, 'cycle frequency diagnostic')


def check_census():
    from fractions import Fraction
    from census import census
    # Compute an independent matrix-tree cofactor via fraction-preserving elimination.
    for w,h in [(2,2),(3,2),(4,3)]:
        size=w*h-1
        a=[[Fraction(0) for j in range(size)] for i in range(size)]
        for u in range(w*h):
            for v in ([u+1] if u%w+1<w else []) + ([u+w] if u+w<w*h else []):
                if u<size:a[u][u]+=1
                if v<size:a[v][v]+=1
                if v<size and u<size:a[v][u]-=1;a[u][v]-=1
        determinant=Fraction(1)
        for i in range(size):
            pivot=a[i][i]
            determinant*=pivot
            for j in range(i+1,size):
                ratio=a[j][i]/pivot
                for k in range(i+1,size):
                    a[j][k]-=ratio*a[i][k]
        rows,summary=census(w,h)
        check(len(rows)==determinant,'exact census count vs matrix tree')
    keyed={r['mask']:r for r in rows}
    pair=summary['strict_metric_reversal']
    first=keyed[pair['smaller_mean_larger_p95']];second=keyed[pair['larger_mean_smaller_p95']]
    check(Fraction(first['edge_mean'])<Fraction(second['edge_mean']) and first['edge_p95']>second['edge_p95'],'metric reversal')
    import tempfile,subprocess,sys
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/'out'
        subprocess.run([sys.executable,'-B',str(HERE/'census.py'),'4','3',str(dest)],check=True)
        for f in ('trees.csv','summary.json'):
            check((dest/f).read_bytes()==(HERE/'evidence'/'census'/f).read_bytes(),f)
    print('PASS: matrix-tree counts on three grids and full census of 2415 trees')


if __name__ == '__main__':
    check_census()
    cycle_oracle()
    replay_and_errors()
    trials, routes = oracle_audit()
    print(f'PASS: four-cycle support and frequencies; clean replay; CLI error paths; '
          f'{trials} trees and {routes} routes independently checked')
