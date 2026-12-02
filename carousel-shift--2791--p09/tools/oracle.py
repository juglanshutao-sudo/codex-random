"""Independent reference. Physical slot arrays, exhaustive per-depth frontiers."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS = "OIWT"

def solve(level):
    outer = [0] * 6
    for i, bag in enumerate(level['bags'], 1):
        outer[bag['start']] = i
    initial = (tuple(outer), (0,) * 6)
    frontier = {initial: ''}
    expanded = 0
    for t in range(max(b['due'] for b in level['bags'])):
        following = {}
        gate = level['bridges'][t % len(level['bridges'])]
        for (out, inside), path in frontier.items():
            expanded += 1
            for op in OPS:
                a, b = list(out), list(inside)
                if op == 'O':
                    a.insert(0, a.pop())
                if op == 'I':
                    b.append(b.pop(0))
                if op == 'T':
                    if gate is None or not a[gate] or b[gate]:
                        continue
                    b[gate], a[gate] = a[gate], 0
                for i, bag in enumerate(level['bags'], 1):
                    if b[bag['exit']] == i:
                        b[bag['exit']] = 0
                state = tuple(a), tuple(b)
                if not any(a) and not any(b):
                    return {'minimum': t+1, 'route': path+op, 'expanded': expanded}
                pending = set(a+b) - {0}
                if all(level['bags'][i-1]['due'] > t+1 for i in pending):
                    following.setdefault(state, path+op)
        frontier = following
    return {'minimum': None, 'route': None, 'expanded': expanded}

if __name__ == '__main__':
    levels = json.loads((ROOT / 'levels.json').read_text())
    print(json.dumps({l['id']: solve(l) for l in levels}, indent=2))
