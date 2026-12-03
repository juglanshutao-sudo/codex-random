"""Alternate forward breadth-first expansion, keeping one predecessor per term."""
from collections import deque
from itertools import islice
from terms import successors, walk

MAX_TERM_NODES = 2048


class Frontier:
    def __init__(self, root):
        self.seen = {root: None}
        self.queue = deque([(root, 0)])
        self.normal = None
        self.stops = set()

    def closed_set(self):
        indices = {t: i for i, t in enumerate(self.seen)}
        nodes = []
        for t, edge in self.seen.items():
            node = dict(term=str(t))
            if edge is not None:
                parent, rule, pos = edge
                node.update(parent=indices[parent], rule=rule, position=list(pos))
            nodes.append(node)
        return nodes

    def path(self, term):
        steps = []
        while self.seen[term] is not None:
            parent, rule, pos = self.seen[term]
            steps.append(dict(rule=rule, position=list(pos), result=str(term)))
            term = parent
        return list(reversed(steps))


def bounded_search(rules, left, right, depth, states):
    sides = [Frontier(left), Frontier(right)]

    def witness(kind, targets):
        return dict(status=kind, paths=[s.path(t) for s, t in zip(sides, targets)])

    if left == right:
        return witness('joined', [left, right])
    while any(s.queue for s in sides):
        for index, side in enumerate(sides):
            other = sides[1 - index]
            if not side.queue:
                continue
            term, distance = side.queue.popleft()
            reducible = False
            for child, rule, pos in successors(rules, term):
                reducible = True
                if next(islice(walk(child), MAX_TERM_NODES, None), None) is not None:
                    side.stops.add('term-size')
                    continue
                if child in side.seen:
                    continue
                if distance >= depth:
                    side.stops.add('depth')
                    continue
                if len(side.seen) >= states:
                    side.stops.add('states')
                    continue
                side.seen[child] = (term, rule, pos)
                side.queue.append((child, distance + 1))
                if child in other.seen:
                    return witness('joined', [child, child])
            if not reducible:
                side.normal = term
                if other.normal is not None and other.normal != term:
                    return witness('distinct-normal-forms', [s.normal for s in sides])
    if not any(s.stops for s in sides):
        # Every retained node was expanded and every successor was retained.
        # Any intersection would already have produced a join.
        return dict(status='disjoint-closed-sets', sets=[s.closed_set() for s in sides])
    return dict(status='unknown', observations=[
        dict(visited=len(s.seen), limits=sorted(s.stops)) for s in sides])
