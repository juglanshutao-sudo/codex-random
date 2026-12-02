"""Verify every physical rotation using absolute clock cycles and raw duration totals."""
import csv
import gzip
import itertools
import json
from pathlib import Path
import sys


def totals(case, pos):
    slots = case['slots']
    paths = {}
    for name, trace in case['paths'].items():
        clock = initial = pos[trace[0]]
        working = 0
        for src, dst in zip(trace, trace[1:]):
            duration = 1 + case['instructions'][src]
            ready = clock + duration
            # Earliest occurrence of the target slot on a time axis extended over all turns.
            turns = -((pos[dst]-ready)//slots)
            clock = pos[dst] + turns*slots
            working += duration
        assert (clock-initial)%slots==0
        paths[name] = clock-initial-working
    return paths


root = Path(sys.argv[1])
summary = json.loads((root/'evidence/summary.json').read_text())
for slug, published in summary.items():
    case = json.loads((root/'examples'/f'{slug}.json').read_text())
    code, slots = list(case['instructions']), case['slots']
    with gzip.open(root/'evidence'/f'{slug}.csv.gz', 'rt') as f:
        archived = {tuple(int(r[s]) for s in code):{p:int(r[p]) for p in case['paths']} for r in csv.DictReader(f)}
    pairs = {}
    physical = 0
    for v in itertools.permutations(range(slots), len(code)):
        pos = dict(zip(code, v))
        per_path = totals(case, pos)
        anchor = tuple((p-v[0])%slots for p in v)
        assert per_path == archived[anchor]
        physical += 1
        if v[0]: 
            continue
        pairs[v] = {name:sum(per_path[k]*w for k,w in f.items()) for name,f in case['profiles'].items()}
    assert len(archived)==len(pairs) and physical==slots*len(pairs)
    floor = {p:min(r[p] for r in pairs.values()) for p in case['profiles']}
    assert floor==published['floors']
    ties = [v for v in pairs if pairs[v]['train']==floor['train']]
    assert len(ties)==published['ties']
    assert [published['layouts']['exact'][s] for s in code] == list(min(ties))
    hold = [pairs[v]['holdout'] for v in ties]
    assert published['tie_ranges']['holdout']==[min(hold),max(hold)]
    for method, layout in published['layouts'].items():
        v = tuple(layout[s] for s in code)
        for p,data in published['profiles'].items():
            assert data[method]['wait'] == pairs[v][p]
            assert data[method]['gap'] == pairs[v][p]-floor[p]
            pt = case['profiles'][p]
            edges = sum((len(case['paths'][k])-1)*w for k,w in pt.items())
            work = sum(sum(1+case['instructions'][s] for s in case['paths'][k][:-1])*w for k,w in pt.items())
            cycles = sum(pt.values())
            assert data[method]['wait_per_edge']==pairs[v][p]/edges
            assert data[method]['turns_per_cycle']==(work+pairs[v][p])/(slots*cycles)
    print(slug, "physical", physical, "anchored",len(archived), "optimal ties", len(ties),
          "train floor", floor['train'], "test floor", floor['holdout'], "all training optima on test",min(hold),max(hold))
