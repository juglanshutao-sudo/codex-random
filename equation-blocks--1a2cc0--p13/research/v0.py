"""Small exhaustive oracle and a frozen feasibility experiment."""
from collections import defaultdict


def maximum_matchings(rows, cols, edges):
    candidates = []
    def visit(i, chosen, used):
        if i == len(rows):
            candidates.append(frozenset(chosen))
            return
        visit(i + 1, chosen, used)
        r = rows[i]
        for c in cols:
            if (r, c) in edges and c not in used:
                visit(i + 1, chosen + [(r, c)], used | {c})
    visit(0, [], set())
    best = max(map(len, candidates))
    return [m for m in candidates if len(m) == best]


def reachable(graph, starts):
    found = set(starts)
    todo = list(found)
    while todo:
        for v in graph[todo.pop()]:
            if v not in found:
                found.add(v)
                todo.append(v)
    return found


def spike():
    rows = ['setA', 'setB', 'ax', 'bx', 'split']
    cols = ['p', 'a', 'b', 's', 't']
    edges = {('setA','p'), ('setB','p'), ('ax','a'), ('ax','b'),
             ('bx','a'), ('bx','b'), ('split','s'), ('split','t')}
    maxima = maximum_matchings(rows, cols, edges)
    never_fixed_r = set.union(*(set(rows) - dict(m).keys() for m in maxima))
    never_fixed_c = set.union(*(set(cols) - {c for _, c in m} for m in maxima))
    for m in maxima:
        g, gt = defaultdict(set), defaultdict(set)
        for r, c in edges:
            a, b = (('c', c), ('r', r)) if (r, c) in m else (('r', r), ('c', c))
            g[a].add(b)
            gt[b].add(a)
        over = reachable(g, [('r', r) for r in set(rows) - dict(m).keys()])
        under = reachable(gt, [('c', c) for c in set(cols) - {c for _, c in m}])
        assert {r for side,r in over if side=='r'} == never_fixed_r
        assert {c for side,c in under if side=='c'} == never_fixed_c
    print(f"maximum matchings: {len(maxima)}, rank: {len(maxima[0])}")
    print("potentially unmatched equations:", sorted(never_fixed_r))
    print("potentially unmatched unknowns:", sorted(never_fixed_c))
    print("alternating partitions agreed for every matching")
if __name__ == '__main__':
    spike()
