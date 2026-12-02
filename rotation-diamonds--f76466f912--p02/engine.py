"""Small strict complete two-sided markets. Participants and positions are zero-based."""
from collections import deque
from itertools import combinations


def validate(case):
    if not isinstance(case, dict) or set(case) != {"left", "right"}:
        raise ValueError("input must contain exactly left and right")
    left, right = case["left"], case["right"]
    if not isinstance(left, list) or not isinstance(right, list) or len(left) != len(right):
        raise ValueError("equal numbers of left and right preference lists required")
    n = len(left)
    if not 1 <= n <= 7:
        raise ValueError("supported market size is 1 through 7")
    for side, rows in case.items():
        for person, row in enumerate(rows):
            if (not isinstance(row, list) or len(row) != n or any(type(x) is not int for x in row)
                    or sorted(row) != list(range(n))):
                raise ValueError(f"{side}[{person}] must be a permutation of 0..{n-1}")
    return left, right


def intervene(case, side, person, pos):
    left, _ = validate(case)
    n = len(left)
    if side not in ("left", "right") or not 0 <= person < n or not 0 <= pos < n-1:
        raise ValueError("swap requires a side, valid person and non-final zero-based position")
    changed = {name: [row[:] for row in rows] for name, rows in case.items()}
    row = changed[side][person]
    row[pos], row[pos+1] = row[pos+1], row[pos]
    return changed


def rank(rows):
    return [[row.index(i) for i in range(len(rows))] for row in rows]


def start(left, ranks):
    n = len(left)
    held = [None] * n
    next_pos = [0] * n
    free = deque(range(n))
    while free:
        i = free.popleft()
        j = left[i][next_pos[i]]
        next_pos[i] += 1
        old = held[j]
        if old is None or ranks[j][i] < ranks[j][old]:
            held[j] = i
            if old is not None:
                free.append(old)
        else:
            free.append(i)
    return tuple(held.index(i) for i in range(n))


def successors(left, ranks, match):
    # Point to the current partner of the first willing person below one's partner.
    owner = {j: i for i, j in enumerate(match)}
    follows = {}
    for i, row in enumerate(left):
        for j in row[row.index(match[i])+1:]:
            if ranks[j][i] < ranks[j][owner[j]]:
                follows[i] = owner[j]
                break
    visited = set()
    for i in follows:
        trail = {}
        while i in follows and i not in trail and i not in visited:
            trail[i] = len(trail)
            i = follows[i]
        visited.update(trail)
        if i in trail:
            cycle = list(trail)[trail[i]:]
            moves = tuple(sorted((l, match[l], match[follows[l]]) for l in cycle))
            result = list(match)
            for l, _, j in moves:
                result[l] = j
            yield moves, tuple(result)


def code(state):
    return "".join(map(str, state))


def label(moves):
    return "/".join(f"{i}:{old}>{new}" for i, old, new in moves)


def explore(case):
    left, right = validate(case)
    ranks = rank(right)
    root = start(left, ranks)
    paths = {root: 1}
    eliminated = {root: frozenset()}
    edges = {}
    queue = deque([root])
    while queue:
        state = queue.popleft()
        edges[state] = dict(sorted(successors(left, ranks, state)))
        for moves, child in edges[state].items():
            past = eliminated[state] | {moves}
            if moves in eliminated[state]:
                raise RuntimeError("rotation repeated on one path")
            if child not in eliminated:
                eliminated[child] = past
                paths[child] = 0
                queue.append(child)
            elif eliminated[child] != past:
                raise RuntimeError("path-dependent eliminated set")
            # Breadth-first order; each cover adds one eliminated rotation.
            paths[child] += paths[state]
    sinks = [s for s in edges if not edges[s]]
    if len(sinks) != 1:
        raise RuntimeError("expected exactly one terminal state")
    sink, = sinks
    rotations = eliminated[sink]
    before = sorted((label(a), label(b)) for a in rotations for b in rotations if a != b
                    and all(b not in past or a in past for past in eliminated.values()))
    diamonds = []
    for state, choices in sorted(edges.items()):
        for a, b in combinations(choices, 2):
            via_a, via_b = choices[a], choices[b]
            end = edges[via_a].get(b)
            if end is None or end != edges[via_b].get(a):
                raise RuntimeError("co-exposed rotations failed diamond check")
            diamonds.append(dict(start=code(state), first=[label(a),label(b)],
                                 via=[code(via_a),code(via_b)], end=code(end)))
    return dict(start=code(root), end=code(sink), states=sorted(map(code, edges)),
                paths=paths[sink], rotations=sorted(map(label, rotations)), precedes=before,
                edges=[dict(source=code(s), rotation=label(m), target=code(t))
                       for s in sorted(edges) for m,t in edges[s].items()],
                diamonds=diamonds)


def replay(graph, moves):
    state = graph["start"]
    trace = [state]
    for move in moves:
        choices = {e["rotation"]: e["target"] for e in graph["edges"] if e["source"] == state}
        if move not in choices:
            raise ValueError(f"{move} unavailable in {state}; choices {sorted(choices)}")
        state = choices[move]
        trace.append(state)
    return trace
