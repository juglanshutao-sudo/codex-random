"""Reviewer oracle. Run from the batch reviews directory or any cwd."""
from itertools import product
import json
from pathlib import Path
from random import Random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3].parent / 'jug-calendar--f9ea--p12'
sys.path.insert(0, str(ROOT))
import jug


def oracle(spec):
    rows = spec['jugs']
    caps = [r['capacity'] for r in rows]
    start = tuple(r['start'] for r in rows)
    states = list(product(*(range(c + 1) for c in caps)))
    targets = spec['goal']
    def satisfied(s):
        if 'any' in targets:
            return targets['any'] in s
        return all(s[i] == targets['volumes'].get(row['name'], s[i]) for i, row in enumerate(rows))
    edges = {}
    for state in states:
        next_states = []
        for i in range(len(caps)):
            for op in spec['operations']:
                for j in range(len(caps)) if op == 'pour' else [i]:
                    after = list(state)
                    if op == 'fill':
                        after[i] = caps[i]
                    elif op == 'empty':
                        after[i] = 0
                    elif i != j:
                        # One unit at a time; intermediate poses are not graph nodes.
                        while after[i] and after[j] < caps[j]:
                            after[i] -= 1
                            after[j] += 1
                    if after != list(state):
                        next_states.append(tuple(after))
        edges[state] = next_states
    # Solve shortest distance *to any goal* for every possible start by synchronous relaxation.
    dist = {s: 0 for s in states if satisfied(s)}
    while True:
        update = {s: 1 + min(dist[t] for t in succ if t in dist)
                  for s, succ in edges.items() if s not in dist and any(t in dist for t in succ)}
        if not update:
            break
        dist.update(update)
    if start not in dist:
        return None, 0
    ways = {}
    for state, d in sorted(dist.items(), key=lambda pair:pair[1]):
        ways[state] = 1 if not d else sum(ways[t] for t in edges[state] if dist.get(t) == d - 1)
    return dist[start], ways[start]


def main():
    rng = Random(5712026)
    cases = {'solved': 0, 'unreachable': 0}
    for case in range(180):
        n = rng.randint(2,4)
        caps = [rng.randint(1,4) for _ in range(n)]
        names = list('abcd'[:n])
        rows = [dict(name=k,capacity=c,start=rng.randint(0,c)) for k,c in zip(names,caps)]
        ops = [op for op in ['fill','empty','pour'] if rng.randrange(2)]
        target = ({'any':rng.randint(0,max(caps)+1)} if case % 3 else
                  {'volumes':{k:rng.randint(0,c+1) for k,c in zip(names,caps)}})
        spec = dict(jugs=rows,operations=ops,goal=target)
        expected = oracle(spec)
        puzzle = jug.parse(spec)
        result = jug.solve(puzzle, 50000)
        assert (result.get('distance'), int(result['shortest_routes'])) == expected, (case,spec)
        checked = jug.verify(puzzle,result,50000)
        assert checked['verified'] == result['status']
        cases[result['status']] += 1
    print(f"180 independent cases, seed=5712026: {cases}")
    for name, proof in [('uva571','uva571-proof'),('unreachable','closed-proof')]:
        args = [sys.executable,'-B',str(ROOT/'jug.py'),'verify',str(ROOT/'examples'/f'{name}.json'),
                str(ROOT/'evidence'/f'{proof}.json'),'--budget','1']
        p = subprocess.run(args,text=True,capture_output=True)
        print(name, 'budget=1',p.returncode,(p.stdout or p.stderr).strip())


if __name__ == '__main__':
    main()
