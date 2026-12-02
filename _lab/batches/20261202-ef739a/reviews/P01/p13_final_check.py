"""Recompute practical bands and changes directly from grouped case medians."""
from collections import Counter, defaultdict
from csv import DictReader
import json
from pathlib import Path
from statistics import median
import sys

for directory in map(Path, sys.argv[1:]):
    with (directory / 'pairs.csv').open() as f:
        groups = defaultdict(list)
        for row in DictReader(f):
            groups[(int(row['n']),row['order'],float(row['load']))].append(
                float(row['sparse_ns']) / float(row['bit_ns']))
    reference = json.loads((directory/'summary.json').read_text())
    labels = Counter()
    crossings = []
    previous = {}
    for level in reference['levels']:
        key = level['n'], level['order'], level['load']
        g = groups.pop(key)
        assert len(g) == 3
        label = 'bit' if all(x>1.05 for x in g) else 'sparse' if all(x<1/1.05 for x in g) else 'near-or-mixed'
        assert label == level['classification']
        labels[label] += 1
        old = previous.get(key[:2])
        center = median(g)
        if old and (old[1]<1)!=(center<1):
            crossings.append((key[0],key[1],old[0],key[2]))
        previous[key[:2]] = key[2],center
    assert not groups
    assert crossings == [(x['n'],x['order'],x['from'],x['to']) for x in reference['adjacent_median_sign_changes']]
    print(directory, 'band counts', sorted(labels.items()), 'crossings', crossings)
