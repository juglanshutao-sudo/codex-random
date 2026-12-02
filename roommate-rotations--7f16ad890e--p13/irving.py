"""Irving reduction with symmetric deletions and explicit, simultaneous rotations."""
from collections import deque
from itertools import chain

from oracle import blocking_pairs


def validate(profile):
    if not isinstance(profile, dict) or len(profile) < 2 or len(profile) % 2:
        raise ValueError("偏好须为对象且人数为大于零的偶数")
    names = set(profile)
    if any(not isinstance(p, str) or not p.strip() or not p.isprintable() for p in names):
        raise ValueError("成员名须为非空可打印字符串")
    for p, row in profile.items():
        if (not isinstance(row, list) or len(row) != len(names) - 1
                or any(not isinstance(q, str) for q in row) or set(row) != names - {p}):
            raise ValueError(f"{p} 的一行须把其他所有人各列一次，顺序表示严格偏好")
    return {p: list(profile[p]) for p in sorted(profile)}


def prune(table, offers):
    # Freeze every cutoff before changing any row. A pair can occur twice.
    deleted = {}
    for sender, receiver in offers:
        row = table[receiver]
        for worse in row[row.index(sender) + 1:]:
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
        second = table[p][1]
        p = table[second][-1]
    cycle = path[visits[p]:]
    return path[:visits[p]], [[x, table[x][0], table[x][1]] for x in cycle]


def solve(profile):
    profile = validate(profile)
    table = {p: row.copy() for p, row in profile.items()}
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
        receiver = table[sender][0]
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
            pairs = [[p, row[0]] for p, row in table.items() if p < row[0]]
            if blocking_pairs(profile, pairs):
                raise RuntimeError("内部验证发现阻塞对")
            report["result"] = {"status": "stable", "pairs": pairs}
            return report
        tail, rotation = find_rotation(table, start)
        deleted = prune(table, [(p, second) for p, first, second in rotation])
        events.append({"kind": "rotation", "tail": tail, "cycle": rotation, "deleted": deleted})
        if finish_empty(2, chain.from_iterable(deleted)):
            return report
