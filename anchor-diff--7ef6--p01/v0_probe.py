"""Frozen small full-grid prototype; V1 uses an independent linear-space engine."""
import itertools
import json
import random
import statistics
from collections import Counter


def align(a, b):
    table = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in reversed(range(len(a))):
        for j in reversed(range(len(b))):
            table[i][j] = (1 + table[i + 1][j + 1] if a[i] == b[j] else
                           max(table[i + 1][j], table[i][j + 1]))
    i = j = 0
    ops = []
    while i < len(a) or j < len(b):
        if i < len(a) and j < len(b) and a[i] == b[j]:
            ops.append(('=', a[i])); i += 1; j += 1
        elif i < len(a) and (j == len(b) or table[i + 1][j] >= table[i][j + 1]):
            ops.append(('-', a[i])); i += 1
        else:
            ops.append(('+', b[j])); j += 1
    return ops


def probe(a, b):
    ca, cb = Counter(a), Counter(b)
    pairs = [(i, b.index(x)) for i, x in enumerate(a) if ca[x] == cb[x] == 1]
    paths = []
    for i, j in pairs:
        previous = max((p for p in paths if p[-1][1] < j), key=len, default=[])
        paths.append(previous + [(i, j)])
    anchors = max(paths, key=len, default=[])
    ops = []
    cells = i = j = 0
    for x, y in anchors + [(len(a), len(b))]:
        ops += align(a[i:x], b[j:y]); cells += (x-i)*(y-j)
        if x < len(a):
            ops.append(('=', a[x]))
        i, j = x + 1, y + 1
    consumed = [s for k, s in ops if k != '+']; produced = [s for k, s in ops if k != '-']
    edits = lambda script: sum(k != '=' for k, _ in script)
    return dict(cells=cells, full_cells=len(a)*len(b), edits=edits(ops), optimum=edits(align(a,b)), replay=consumed == a and produced == b)


if __name__ == '__main__':
    rows = []
    for seed in range(16):
        rng = random.Random(seed); a = list(range(80)); b = a[:]
        pos = rng.randrange(78); del b[pos:pos+3]
        pos = rng.randrange(78); b[pos:pos] = [80,81]
        rows.append(dict(seed=seed, **probe(a,b)))
    counterexample = probe(list('xaaa'),list('aaax'))
    print(json.dumps(dict(local=rows, median_ratio=statistics.median(r['cells']/r['full_cells'] for r in rows), crossing=counterexample), indent=2))
    assert all(r['replay'] and r['edits'] <= 1.05*r['optimum'] for r in rows)
    assert statistics.median(r['cells']/r['full_cells'] for r in rows) < .2 and counterexample['replay']
