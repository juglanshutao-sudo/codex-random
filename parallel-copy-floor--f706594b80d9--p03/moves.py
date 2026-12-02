"""Schedules use (destination, source); real locations precede scratch slots."""
import re


def parse(document):
    if not isinstance(document, dict) or set(document) != {"registers", "copies"}:
        raise ValueError('expected an object with "registers" and "copies"')
    names, copies = document["registers"], document["copies"]
    if not isinstance(names, list) or not 1 <= len(names) <= 128:
        raise ValueError("provide 1..128 real register names")
    if any(not isinstance(x, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", x) for x in names):
        raise ValueError("registers must be ASCII identifiers")
    if len(set(names)) != len(names):
        raise ValueError("duplicate register name")
    if not isinstance(copies, list):
        raise ValueError("copies must be a list of [destination, source] pairs")
    indices = {name: i for i, name in enumerate(names)}
    seen = set()
    goal = list(range(len(names)))
    for pair in copies:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("each copy must be [destination, source]")
        if any(not isinstance(x, str) or x not in indices for x in pair):
            raise ValueError(f"unknown register in {pair!r}")
        dst, src = map(indices.__getitem__, pair)
        if dst in seen:
            raise ValueError(f"duplicate destination {names[dst]}")
        goal[dst] = src
        seen.add(dst)
    return names, tuple(goal)


def snapshot(goal):
    width = len(goal)
    active = [(d, s) for d, s in enumerate(goal) if d != s]
    sources = sorted({s for _, s in active})
    slots = {s: width + i for i, s in enumerate(sources)}
    return [(slots[s], s) for s in sources] + [(d, slots[s]) for d, s in active]


def greedy(goal):
    scratch = len(goal)
    pending = {d: s for d, s in enumerate(goal) if d != s}
    moves = []
    while pending:
        sources = set(pending.values())
        ready = next((d for d in pending if d not in sources), None)
        if ready is not None:
            moves.append((ready, pending.pop(ready)))
        else:
            # With a unique writer per remaining destination, this is a union
            # of disjoint cycles. Draining the broken one frees scratch again.
            cut = next(iter(pending))
            moves.append((scratch, cut))
            for dst, src in pending.items():
                if src == cut:
                    pending[dst] = scratch
    return moves


def scratch_count(width, moves):
    return len({slot for step in moves for slot in step if slot >= width})


def simulate(width, moves):
    """Trace distinct entry symbols, including initially unspecified scratch."""
    size = max([width - 1] + [i for move in moves for i in move]) + 1
    state = list(range(size))
    yield tuple(state)
    for dst, src in moves:
        if not 0 <= dst < size or not 0 <= src < size:
            raise ValueError("invalid location in move")
        state[dst] = state[src]
        yield tuple(state)


def verify(goal, moves):
    final = None
    for final in simulate(len(goal), moves):
        pass
    if final[:len(goal)] != tuple(goal):
        raise ValueError(f"incorrect schedule: expected {goal}, produced {final}")
