"""Irving reductions, emitting the decisions needed for independent replay."""
from collections import deque


def solve(prefs):
    table = {p: list(prefs[p]) for p in sorted(prefs)}
    free = deque(table)
    held = {}
    steps = []

    def remove(a, b):
        table[a].remove(b)
        table[b].remove(a)

    def result():
        empty = [p for p in table if not table[p]]
        if empty:
            return {"schema": "roomrotor/1", "status": "impossible", "empty": empty, "steps": steps}
        pairs = [[p, row[0]] for p, row in table.items() if p < row[0]]
        return {"schema": "roomrotor/1", "status": "stable", "pairs": pairs, "steps": steps}

    while free:
        a = free.popleft()
        b = table[a][0]
        old = held.get(b)
        if old is not None:
            free.append(old)
        held[b] = a
        suffix = table[b][table[b].index(a) + 1:]
        steps.append({"kind": "proposal", "from": a, "to": b, "rejected": suffix})
        for loser in suffix:
            remove(b, loser)
        if any(not table[p] for p in suffix):
            return result()

    while True:
        start = next((p for p, row in table.items() if len(row) > 1), None)
        if start is None:
            return result()
        path, positions = [], {}
        p = start
        while p not in positions:
            positions[p] = len(path)
            path.append(p)
            p = table[table[p][1]][-1]
        cycle = path[positions[p]:]
        # All cutoffs refer to the same pre-rotation table.
        cuts = set()
        for x in cycle:
            receiver = table[x][1]
            suffix = table[receiver][table[receiver].index(x) + 1:]
            cuts.update(tuple(sorted((receiver, z))) for z in suffix)
        edges = sorted(cuts)
        steps.append({"kind": "rotation", "cycle": cycle, "removed": [list(e) for e in edges]})
        for a, b in edges:
            remove(a, b)
        if any(not row for row in table.values()):
            return result()
