"""Audit the exported pitches and lower-bound cycles as a CLI consumer."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile


PITCH = 'C Db D Eb E F F# G Ab A Bb B'.split()


def check(score, budget, mode, path):
    path.write_text(json.dumps(score))
    proc = subprocess.run([sys.executable,'-B','compass.py','solve',str(path),
                           '--budget',str(budget),'--mode',mode], capture_output=True, check=True)
    sol = json.loads(proc.stdout)
    nodes_by_group = {}
    node_pitch = {}
    first, last = {}, {}
    valid_edges = []
    feasible_error = 0.0
    root0 = sol['note_table'][0]['notes'][0]['node']
    for i, (label, row) in enumerate(zip(score,sol['note_table'],strict=True)):
        minor = label.endswith('m')
        root = PITCH.index(label.removesuffix('m'))
        tones = [root, (root+(3 if minor else 4))%12, (root+7)%12]
        ratio = [10,12,15] if minor else [4,5,6]
        steps = [0,3 if minor else 4,7]
        curr = {}
        for pc,n in zip(tones,row['notes'],strict=True):
            node = n['node']
            assert pc == PITCH.index(n['pc'])
            offset = n['offset_cents']
            assert (pc,offset) == node_pitch.setdefault(node,(pc,offset))
            curr[pc] = node
            if mode == 'fixed' or i == len(score)-1:
                if pc in first:
                    assert node == first[pc]
            if pc in last:
                assert curr[pc] == last[pc]
            # A group is a contiguous run, wrapped through the cut at row zero.
            if mode == 'adaptive' and not (pc in last or i == len(score)-1):
                nodes_by_group.setdefault(pc, []).append(node)
            first.setdefault(pc,node)
        ids = [curr[p] for p in tones]
        offsets = [node_pitch[n][1] for n in ids]
        assert abs(offsets[0]) <= budget + 1e-8
        if i == 0:
            assert abs(offsets[0]) < 1e-9
        valid_edges += [(root0,ids[0],budget,0),(ids[0],root0,budget,0)]
        for a,b in [(0,1),(0,2),(1,2)]:
            d = 1200*math.log2(ratio[b]/ratio[a])-100*(steps[b]-steps[a])
            feasible_error = max(feasible_error, abs(offsets[b]-offsets[a]-d))
            valid_edges += [(ids[a],ids[b],d,1),(ids[b],ids[a],-d,1)]
        last = curr
    # The final run for a returning pitch can merge with the opening run.
    for groups in nodes_by_group.values():
        if len(groups)>1 and groups[0] == groups[-1]:
            groups = groups[:-1]
        assert len(groups) == len(set(groups))
    cycle = sol['lower_bound_cycle']
    lower = 0.0
    for k,e in enumerate(cycle):
        assert e['v'] == cycle[(k+1)%len(cycle)]['u']
        assert any((u,v,s) == (e['u'],e['v'],e['stretch']) and abs(base-e['base']) < 1e-9
                   for u,v,base,s in valid_edges)
    if cycle:
        lower = -sum(e['base'] for e in cycle)/sum(e['stretch'] for e in cycle)
    assert abs(feasible_error - sol['metrics']['worst_cents']) < 1e-9
    assert -1e-9 < feasible_error-lower < 1e-5
    return feasible_error, feasible_error-lower


scores = json.loads(Path('run/scores.json').read_text())
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/'score.json'
    max_gap = 0.0
    with open('run/frontier.csv') as f:
        for row in csv.DictReader(f):
            for mode in ['fixed','adaptive']:
                err,gap = check(scores[row['loop']],int(row['budget']),mode,path)
                assert abs(float(row[f'{mode}_worst'])-err) < 1e-8
                max_gap = max(max_gap,gap)
    print(f'126 solutions: largest feasible minus certified lower bound {max_gap:.9g} cents')
    loop = scores['BC-3'][:-1]
    for ix in [0,2]:
        opened = loop[ix:]+loop[:ix]+[loop[ix]]
        fixed,adaptive = [check(opened,8,m,path)[0] for m in ['fixed','adaptive']]
        print(f'BC-3 start index {ix} ({opened[0]}): fixed={fixed:.8f} adaptive={adaptive:.8f} '
              f'drop={100*(1-adaptive/fixed):.5f}%')
