"""Exhaustively find a public-information strategy that guarantees a strong charter."""
from functools import cache
from itertools import permutations, product, combinations
import json

orders = list(permutations(range(3)))
pairs = list(combinations(range(3), 2))
questions = list(product(pairs, repeat=2))
worlds = list(product(orders, repeat=3))

def strong(world, assignment):
    ranks = [order.index(item) for order, item in zip(world, assignment)]
    return max(ranks) < 2 and ranks.count(0) >= 2

def count(world, question):
    voters, (left, right) = question
    return sum(world[v].index(left) < world[v].index(right) for v in voters)

valid = [w for w in worlds if any(strong(w, a) for a in orders)]
answers = [[count(w, q) for q in questions] for w in valid]
charters = [set(i for i, a in enumerate(orders) if strong(w, a)) for w in valid]

@cache
def strategy(pool):
    shared = set.intersection(*(charters[i] for i in pool))
    if shared:
        return 0, min(shared), 'file'
    best = (10, -1, 'ask')
    for qi in range(9):
        bins = [tuple(i for i in pool if answers[i][qi] == n) for n in range(3)]
        if pool in bins:
            continue
        depth = 1 + max(strategy(group)[0] for group in bins if group)
        best = min(best, (depth, qi, 'ask'))
    return best

if __name__ == '__main__':
    from collections import Counter
    depths = Counter()
    first = strategy(tuple(range(len(valid))))
    for wi, w in enumerate(valid):
        pool = tuple(range(len(valid)))
        steps = 0
        while True:
            _, action, kind = strategy(pool)
            if kind == 'file':
                assert action in charters[wi]
                depths[steps] += 1
                break
            pool = tuple(i for i in pool if answers[i][action] == answers[wi][action])
            steps += 1
    print(json.dumps(dict(profiles=len(worlds), admissible=len(valid),
                          full_question_pool=len(questions), guaranteed_depth=first[0],
                          strategy_depths=dict(sorted(depths.items()))), indent=2))
