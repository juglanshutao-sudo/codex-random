"""Run from the baseline project directory, passing its path as sys.argv[1]."""
import itertools
import json
import random
import subprocess
import sys
from pathlib import Path

src = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(src))
from obst import solve

def profile(order):
    children = {v: [None, None] for v in order}
    for target in order[1:]:
        v = order[0]
        while True:
            side = int(target > v)
            if children[v][side] is None:
                children[v][side] = target
                break
            v = children[v][side]
    counts = []
    for z in range(-1, 2 * len(order)):
        v = order[0]
        visits = 0
        while v is not None:
            visits += 1
            if z == 2 * v:
                break
            v = children[v][z > 2*v]
        counts.append(visits)
    return counts, order[0]

rng = random.Random(331201)
shapes = [profile(order) for order in itertools.permutations(range(5))]
for _ in range(100):
    weights = [rng.choice([0, 1, 7, 101, 2**78]) for _ in range(11)]
    expected = min((sum(w*c for w,c in zip(weights, counts)), root) for counts,root in shapes)
    sample = solve(dict(keys=list(range(5)), p=weights[1::2], q=weights[::2]))
    assert (sample['tree_cost'], sample['roots_by_start'][0][-1]) == expected
print("100 independent five-key weighted cases, all 120 insertion orders per case: matched")
for n in (3, 7, 31, 127):
    data = dict(keys=list(range(n)), p=[1]*n, q=[0]*(n+1))
    hit_tree = solve(data, 'knuth')
    depth = next(v['comparisons'] for v in hit_tree['tree']['nodes'] if v['id'] == 'gap:0')
    data['q'][0] = 10**8
    mixed = solve(data,'knuth')
    print("n, hit_root, actual_cost_of_hit_tree, joint_root, joint_cost:", n, hit_tree['tree']['root'],
          hit_tree['tree_cost'] + 10**8 * depth, mixed['tree']['root'], mixed['tree_cost'])

def cli(raw):
    p = subprocess.run([sys.executable,'-B',str(src/'obst.py'),'-'],
                       input=raw.encode(), capture_output=True)
    print("exit",p.returncode, "stderr",p.stderr.decode().splitlines()[-1:] )

cli(json.dumps(dict(keys=[chr(0xD800)], p=[1], q=[0,0])))
cli('{"keys":[1],"p":[' + '9'*4300 + '],"q":[1,0]}')
