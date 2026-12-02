"""Bounded pre-production check; run directly, independent of the game engine."""
from collections import deque
from itertools import combinations, permutations
import json

worlds = [''.join(p) for p in permutations('ABCDE')]
questions = [''.join(p) for p in combinations('ABCDE', 2)]
left = frozenset(w for w in worlds if w.index('B') < w.index('A') and 'BD' in w)
# The distance clue means exactly one intervening cylinder, in either direction.
adjacent = frozenset(w for w in worlds if abs(w.index('A') - w.index('D')) == 1)
right = frozenset(w for w in adjacent if abs(w.index('B') - w.index('C')) == 2)
loose_right = frozenset(w for w in adjacent if abs(w.index('B') - w.index('C')) >= 2)

def reach(a, b, turn, cap=8):
    todo = deque([(a, b, turn, [])])
    seen = set()
    while todo:
        a, b, turn, path = todo.popleft()
        key = (a, b, turn)
        if key in seen:
            continue
        seen.add(key)
        if len(a) == len(b) == 1:
            return path
        if len(path) == cap:
            continue
        for q in questions:
            asker, responder = (a, b) if turn == 0 else (b, a)
            answers = {w.index(q[0]) < w.index(q[1]) for w in responder}
            answer = '?' if len(answers) == 2 else '+' if True in answers else '-'
            updated = frozenset(w for w in asker if (w.index(q[0]) < w.index(q[1])) in answers)
            pair = (updated, responder) if turn == 0 else (responder, updated)
            todo.append((*pair, 1-turn, path + [[q, answer, len(pair[0]), len(pair[1])]]))
    return None

if __name__ == '__main__':
    print(json.dumps(dict(permutations=len(worlds), left=len(left), right=len(right),
                          joint=sorted(left & right), loose_joint=sorted(left & loose_right),
                          shortest=reach(left, right, 0)), indent=2))
