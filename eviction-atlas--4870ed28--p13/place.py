"""Unit-capacity cuckoo placement; each edge has two named candidate endpoints."""
from collections import defaultdict, deque

from data import fingerprint, instance, positions


def vacant_path(pair, table, edges):
    parent = dict.fromkeys(pair)
    queue = deque(parent)
    while queue:
        slot = queue.popleft()
        if slot not in table:
            path = [slot]
            while parent[path[-1]] is not None:
                path.append(parent[path[-1]])
            return path  # free end first
        for alternate in edges[table[slot]]:
            if alternate not in parent:
                parent[alternate] = slot
                queue.append(alternate)
    return None


def component(prefix, key):
    incident = defaultdict(list)
    for name, pair in prefix.items():
        for s in set(pair):
            incident[s].append(name)
    stack = [prefix[key][0]]
    slots, keys = set(), set()
    while stack:
        slot = stack.pop()
        if slot in slots:
            continue
        slots.add(slot)
        for name in incident[slot]:
            if name not in keys:
                keys.add(name)
                stack.extend(prefix[name])
    return {"slots": sorted(slots), "keys": sorted(keys), "deficit": len(keys) - len(slots)}


def place(obj):
    _, edges = instance(obj)
    table, prefix, steps = {}, {}, []
    failed = None
    for key, pair in edges.items():
        prefix[key] = pair
        path = vacant_path(pair, table, prefix)
        if path is None:
            failed = {"key": key, "component": component(prefix, key)}
            break
        moves = []
        for dest, source in zip(path, path[1:]):
            resident = table.pop(source)
            moves.append({"key": resident, "from": source, "to": dest})
            table[dest] = resident
        table[path[-1]] = key
        steps.append({"key": key, "moves": moves, "to": path[-1]})
    return {"format": "eviction-atlas/1", "input_sha256": fingerprint(obj), "steps": steps,
            "failure": failed, "table": positions(table),
            "unattempted": list(edges)[len(prefix):]}
