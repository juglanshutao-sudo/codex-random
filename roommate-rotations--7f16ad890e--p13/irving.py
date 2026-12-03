"""Irving reduction with symmetric deletions and explicit, simultaneous rotations."""
from collections import deque
from itertools import chain

from oracle import blocking_pairs


from profiles import validate


class Shortlist:
    """Keep both directions of every live row link, including its endpoints."""
    def __init__(self, row):
        self.first, self.last = row[0], row[-1]
        self.after = dict(zip(row, row[1:] + [None]))
        self.before = dict(zip(row, [None] + row[:-1]))

    def __len__(self):
        return len(self.after)

    def successors(self, name):
        name = self.after[name]
        while name is not None:
            yield name
            name = self.after[name]

    def remove(self, name):
        left, right = self.before.pop(name), self.after.pop(name)
        if left is None:
            self.first = right
        else:
            self.after[left] = right
        if right is None:
            self.last = left
        else:
            self.before[right] = left


def prune(table, offers):
    # Freeze every cutoff before changing any row. A pair can occur twice.
    deleted = {}
    for sender, receiver in offers:
        row = table[receiver]
        for worse in row.successors(sender):
            pair = tuple(sorted([receiver, worse]))
            deleted[pair] = None
    for a, b in deleted:
        table[a].remove(b)
        table[b].remove(a)
    return [list(pair) for pair in deleted]


def find_rotation(table, start):
    visits, path = {}, []
    p = start
    while p not in visits:
        visits[p] = len(path)
        path.append(p)
        second = table[p].after[table[p].first]
        p = table[second].last
    cycle = path[visits[p]:]
    return path[:visits[p]], [[x, table[x].first, table[x].after[table[x].first]] for x in cycle]


def solve(profile):
    profile = validate(profile)
    table = {p: Shortlist(row) for p, row in profile.items()}
    events = []
    report = {"format": "roommates-1", "profile": profile, "events": events}
    queue, held = deque(profile), {}

    def finish_empty(phase, candidates):
        empty = sorted({p for p in candidates if not table[p]})
        if empty:
            report["result"] = {"status": "impossible", "phase": phase, "empty": empty}
        return bool(empty)

    while queue:
        sender = queue.popleft()
        receiver = table[sender].first
        displaced = held.get(receiver)
        if displaced is not None:
            queue.append(displaced)
        held[receiver] = sender
        deleted = prune(table, [(sender, receiver)])
        events.append({"kind": "offer", "sender": sender, "receiver": receiver,
                       "displaced": displaced, "deleted": deleted})
        if finish_empty(1, chain.from_iterable(deleted)):
            return report

    events.append({"kind": "phase1-complete"})
    while True:
        start = next((p for p, row in table.items() if len(row) > 1), None)
        if start is None:
            pairs = [[p, row.first] for p, row in table.items() if p < row.first]
            if blocking_pairs(profile, pairs):
                raise RuntimeError("内部验证发现阻塞对")
            report["result"] = {"status": "stable", "pairs": pairs}
            return report
        tail, rotation = find_rotation(table, start)
        deleted = prune(table, [(p, second) for p, first, second in rotation])
        events.append({"kind": "rotation", "tail": tail, "cycle": rotation, "deleted": deleted})
        if finish_empty(2, chain.from_iterable(deleted)):
            return report
