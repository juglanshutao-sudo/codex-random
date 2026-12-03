"""Independent endpoint/traversal move enumeration and finite-game certificate checker."""
import json
from functools import cache
from math import isqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
proofs = json.loads((ROOT / 'examples/certificates.json').read_text())
def clear(board, a, b):
    n = isqrt(len(board))
    ar, ac = divmod(a, n)
    br, bc = divmod(b, n)
    dr, dc = br - ar, bc - ac
    if a == b or (dr and dc and abs(dr) != abs(dc)):
        return False
    sr, sc = (dr > 0)-(dr < 0), (dc > 0)-(dc < 0)
    return all(board[(ar + t*sr)*n + ac + t*sc] == '.'
               for t in range(1, max(abs(dr), abs(dc))+1))

@cache
def actions(board, side):
    result = {}
    for a, p in enumerate(board):
        if p != side:
            continue
        for b, q in enumerate(board):
            if q != '.' or not clear(board, a, b):
                continue
            moved = list(board)
            moved[a], moved[b] = '.', side
            for c in range(len(board)):
                if clear(moved, b, c):
                    child = moved.copy()
                    child[c] = '#'
                    result[a, b, c] = ''.join(child)
    return result

def flip(side):
    return 'B' if side == 'W' else 'W'

@cache
def optimal(board, side):
    children = [optimal(child, flip(side)) for child in actions(board, side).values()]
    wins = [d+1 for w,d in children if not w]
    return (True, min(wins)) if wins else (False, max((d+1 for w,d in children),default=0))

def verify(record):
    nodes = record['nodes']
    visited = set()
    def visit(board, side):
        key = side+board
        if key in visited:
            return
        visited.add(key)
        node = nodes[key]
        options = actions(board, side)
        listed = [tuple(m) for m in node['choices']]
        assert len(set(listed)) == len(listed)
        if node['win']:
            assert len(listed) == 1
        else:
            assert set(listed) == set(options)
        for move in listed:
            child = options[move]
            assert nodes[flip(side)+child]['win'] != node['win']
            visit(child, flip(side))
    board, side = record['board'], record['side']
    visit(board, side)
    assert visited == set(nodes)
    assert nodes[side+board]['win'] == record['win']
    assert optimal(board,side) == (record['win'],record['plies'])
    root = actions(board,side)
    listed = {tuple(r['move']):(r['win'],r['plies']) for r in record['alternatives']}
    assert len(listed) == len(record['alternatives']) and set(listed) == set(root)
    for m, child in root.items():
        w, d = optimal(child,flip(side))
        assert listed[m] == (not w,d+1)
    for move in record['line']:
        w,d = optimal(board,side)
        board = actions(board,side)[tuple(move)]
        side = flip(side)
        assert optimal(board,side) == (not w,d-1)
    assert not actions(board,side)
    return len(visited)

if __name__ == '__main__':
    for name,r in proofs.items():
        print(name, 'verified proof nodes', verify(r), 'exact plies',r['plies'],
              'legal opening choices',len(r['alternatives']))
    print('Independent exhaustive positions',optimal.cache_info().currsize)
