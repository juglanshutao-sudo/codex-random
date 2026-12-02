"""Check resource bounds against independent exhaustive packing into unlabeled boxes."""
from itertools import combinations_with_replacement
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from shelf import solve

def optimum(items):
    # Set of feasible load multisets; uncapped, no heuristic or solver bounds.
    loads = {()}
    for x in items:
        nxt = set()
        for state in loads:
            nxt.add(tuple(sorted((*state, x))))
            for i, y in enumerate(state):
                if x + y <= 10:
                    nxt.add(tuple(sorted((*state[:i], x+y, *state[i+1:]))))
        loads = nxt
    return min(map(len, loads))

cases = intervals = 0
first = None
for items in combinations_with_replacement((2,3,4,5,6,7), 8):
    truth = optimum(items)
    for budget in (0,1,7,10000):
        r = solve(10, items, budget)
        assert r['lower'] <= truth <= r['upper']
        ids = [i for box in r['witness'] for i in box]
        assert sorted(ids) == list(range(len(items)))
        assert all(sum(items[i] for i in box) <= 10 for box in r['witness'])
        assert r['nodes'] <= budget
        if budget == 10000:
            assert r['lower'] == truth == r['upper']
        if r['lower'] < r['upper']:
            intervals += 1
            if first is None:
                first = (items, budget, truth, r['lower'], r['upper'])
    cases += 1
print(f'{cases} multisets × 4 budgets; {intervals} unresolved intervals; all valid')
print('first unresolved instance, budget, optimum, lower, upper:', first)
