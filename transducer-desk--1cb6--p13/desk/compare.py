"""Decide equality of deterministic subsequential partial functions."""
from collections import defaultdict, deque
from dataclasses import dataclass

from .core import Machine, run


def accepting_paths(machine):
    """For every live state, store a next edge on a shortest path to a final."""
    incoming = defaultdict(list)
    for state, row in machine.arcs.items():
        for char, arc in row.items():
            incoming[arc.target].append((char, state))
    paths = {state: None for state in machine.finals}
    queue = deque(paths)
    while queue:
        state = queue.popleft()
        for char, predecessor in incoming[state]:
            if predecessor not in paths:
                paths[predecessor] = (char, state)
                queue.append(predecessor)
    return paths


def follow(paths, state):
    letters = []
    while paths[state] is not None:
        char, state = paths[state]
        letters.append(char)
    return "".join(letters)


def cancel(a, b):
    """Residuals after deleting the longest common output prefix."""
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return a[i:], b[i:]
    n = min(len(a), len(b))
    return a[n:], b[n:]


@dataclass
class Comparison:
    equivalent: bool
    visited_pairs: int
    witness: str | None = None
    left_output: str | None = None
    right_output: str | None = None
    reason: str | None = None


def compare(left: Machine, right: Machine) -> Comparison:
    """At each live pair, all equivalent paths must have identical residuals."""
    live_l, live_r = accepting_paths(left), accepting_paths(right)
    initial = (left.start, right.start)
    parents = {initial: None}
    delays = {initial: ("", "")}

    def witness(*words):
        for word in words:
            a, b = run(left, word).output, run(right, word).output
            if a != b:
                reason = "domain" if a is None or b is None else "output"
                return Comparison(False, len(parents), word, a, b, reason)
        raise AssertionError("inconsistent residuals must yield a distinguishing input")

    if left.start not in live_l or right.start not in live_r:
        if left.start in live_l:
            return witness(follow(live_l, left.start))
        if right.start in live_r:
            return witness(follow(live_r, right.start))
        return Comparison(True, 0)

    def prefix(pair):
        return follow(parents, pair)[::-1]

    queue = deque([initial])
    while queue:
        pair = queue.popleft()
        p, q = pair
        a, b = delays[pair]
        if (p in left.finals) != (q in right.finals):
            return witness(prefix(pair))
        if p in left.finals and a + left.finals[p] != b + right.finals[q]:
            return witness(prefix(pair))
        lrow, rrow = left.arcs[p], right.arcs[q]
        for char in sorted(lrow.keys() | rrow.keys()):
            lstep, rstep = lrow.get(char), rrow.get(char)
            l_live = lstep is not None and lstep.target in live_l
            r_live = rstep is not None and rstep.target in live_r
            if l_live != r_live:
                suffix = follow(live_l, lstep.target) if l_live else follow(live_r, rstep.target)
                return witness(prefix(pair) + char + suffix)
            if not l_live:
                continue
            target = (lstep.target, rstep.target)
            residual = cancel(a + lstep.output, b + rstep.output)
            if all(residual):
                # Different first symbols survive any continuation, even a final tail.
                return witness(prefix(pair) + char + follow(live_l, target[0]))
            if target not in parents:
                parents[target] = (char, pair)
                delays[target] = residual
                queue.append(target)
            elif residual != delays[target]:
                # One fixed accepting continuation cannot balance two distinct delays.
                suffix = follow(live_l, target[0])
                return witness(prefix(pair) + char + suffix, prefix(target) + suffix)
    return Comparison(True, len(parents))
