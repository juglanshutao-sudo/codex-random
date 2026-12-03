"""Find an observable difference between two deterministic, single-branch charts."""
from collections import deque

from chamber import Chart, Machine, ModelError, TOKEN


def observation(row, mode):
    if mode == "actions":
        return [step for step in row["steps"] if step[0].endswith(".log")]
    return row["active"]


def key(machine):
    return tuple(machine.path), tuple(sorted(machine.memory.items()))


def restore(chart, state):
    machine = Machine(chart)
    path, history = state
    machine.path = list(path)
    machine.memory = dict(history)
    return machine


def prefix(parents, node):
    events = []
    while parents[node] is not None:
        node, event = parents[node]
        events.append(event)
    return events[::-1]


def compare(left, right, events, search, mode="active", limit=10000):
    if not isinstance(events, list) or any(not isinstance(e, str) or not TOKEN.fullmatch(e) for e in events):
        raise ModelError("comparison input must be an array of valid external event names")
    if search and not events:
        raise ModelError("search requires a nonempty alphabet")
    if limit < 1:
        raise ModelError("pair budget must be positive")

    charts = [Chart(data) for data in (left, right)]
    machines = [Machine(c) for c in charts]
    rows = [m.start() for m in machines]

    def result(status, witness, pair_rows, visited):
        return dict(status=status, observation=mode, mode="alphabet" if search else "trace",
                    visited_pairs=visited, events=witness,
                    left=pair_rows[0] if pair_rows else None, right=pair_rows[1] if pair_rows else None)

    def differs(pair_rows):
        return observation(pair_rows[0], mode) != observation(pair_rows[1], mode)

    if differs(rows):
        return result("diverged", [], rows, 1)
    if not search:
        for i, event in enumerate(events):
            rows = [m.step(event) for m in machines]
            if differs(rows):
                return result("diverged", events[:i+1], rows, None)
        return result("same-on-trace", events, rows, None)

    alphabet = list(dict.fromkeys(events))
    start = tuple(key(m) for m in machines)
    queue = deque([start])
    parents = {start: None}
    while queue:
        node = queue.popleft()
        for event in alphabet:
            pair = [restore(chart, snapshot) for chart, snapshot in zip(charts, node)]
            rows = [m.step(event) for m in pair]
            if differs(rows):
                return result("diverged", prefix(parents, node) + [event], rows, len(parents))
            nxt = tuple(key(m) for m in pair)
            if nxt not in parents:
                if len(parents) >= limit:
                    raise ModelError(f"inconclusive: reached budget of {limit} reachable pairs")
                parents[nxt] = (node, event)
                queue.append(nxt)
    return result("same-on-alphabet", [], None, len(parents))
