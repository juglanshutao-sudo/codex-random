"""Factorial certificate verifier. Derives all expected facts from stable bijections."""
from collections import defaultdict
from functools import lru_cache
from itertools import permutations
import json
from math import factorial


def blockers(case, matching):
    unhappy = []
    for l, preference in enumerate(case["left"]):
        for r in preference[:preference.index(matching[l])]:
            row = case["right"][r]
            if row.index(l) < row.index(matching.index(r)):
                unhappy.append((l, r))
    return unhappy


def rotation_between(source, target):
    return "/".join(f"{i}:{old}>{new}" for i, (old, new) in enumerate(zip(source, target))
                    if old != new)


def certificate_fields(case):
    left = case["left"]
    stable = [p for p in permutations(range(len(left))) if not blockers(case, p)]
    ranks = {"".join(map(str, p)): tuple(row.index(j) for row, j in zip(left, p))
             for p in stable}
    lower = {a: {b for b in ranks if a != b and all(x <= y for x, y in zip(ranks[a], ranks[b]))}
             for a in ranks}
    down = {a: sorted(b for b in below if not any(b in lower[middle] for middle in below))
            for a, below in lower.items()}
    top, = (a for a in down if len(lower[a]) == len(stable) - 1)
    end, = (a for a in down if not lower[a])
    edges = [dict(source=a, target=b, rotation=rotation_between(a, b))
             for a in sorted(down) for b in down[a]]
    rotations = sorted({e["rotation"] for e in edges})

    @lru_cache(None)
    def count(state):
        if state == end:
            return 1
        return sum(count(b) for b in down[state])

    # Delete all edges carrying A. B requires A iff no surviving route can use B.
    order = []
    for excluded in rotations:
        reachable, visited_rotations, stack = {top}, set(), [top]
        while stack:
            a = stack.pop()
            for b in down[a]:
                move = rotation_between(a, b)
                if move != excluded:
                    visited_rotations.add(move)
                    if b not in reachable:
                        reachable.add(b)
                        stack.append(b)
        order.extend((excluded, b) for b in rotations if b != excluded and b not in visited_rotations)

    diamonds = []
    for a in down:
        middles = defaultdict(list)
        for b in down[a]:
            for c in down[b]:
                middles[c].append(b)
        for c, middle in middles.items():
            if len(middle) == 1:
                continue
            if len(middle) != 2:
                raise RuntimeError("unexpected two-step interval in dominance order")
            first, second = sorted(middle, key=lambda b: rotation_between(a, b))
            moves = [rotation_between(a, first), rotation_between(a, second)]
            if moves != [rotation_between(second, c), rotation_between(first, c)]:
                raise RuntimeError("inconsistent partner changes around square")
            diamonds.append(dict(start=a, end=c, first=moves, via=[first, second]))
    return dict(states=sorted(down), start=top, end=end, edges=edges, rotations=rotations,
                precedes=order, paths=count(top), diamonds=diamonds)


def verify(case, graph):
    expected = certificate_fields(case)
    stats = dict(bijections=factorial(len(case["left"])), stable=len(expected["states"]),
                 covers=len(expected["edges"]))
    if not isinstance(graph, dict):
        raise ValueError("graph must be a JSON object")
    if "oracle" in graph:
        expected["oracle"] = stats
    for field, wanted in expected.items():
        actual = graph.get(field)
        # Sequence within a single certificate record is meaningful. Collection order is free.
        def canonical(value):
            if isinstance(value, list):
                return sorted(json.dumps(item, sort_keys=True) for item in value)
            return json.dumps(value, sort_keys=True)
        if canonical(actual) != canonical(wanted):
            raise RuntimeError(f"{field} differs from independent certificate")
    return stats
