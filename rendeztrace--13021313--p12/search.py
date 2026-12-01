"""Breadth-first exploration of the product of local process positions."""
from collections import defaultdict, deque


def transitions(program, state):
    receivers = defaultdict(list)
    senders = []
    for pid, pc in enumerate(state):
        if pc == len(program.code[pid]):
            continue
        op = program.code[pid][pc]
        if op.startswith("!"):
            senders.append((pid, op[1:]))
        else:
            receivers[op[1:]].append(pid)
    for sender, channel in senders:
        for receiver in receivers[channel]:
            child = list(state)
            child[sender] += 1
            child[receiver] += 1
            event = {"send": program.names[sender], "receive": program.names[receiver],
                     "channel": channel}
            yield tuple(child), event


def explore(program, limit=10000):
    if type(limit) is not int or limit < 1:
        raise ValueError("state limit must be a positive integer")
    start = (0,) * len(program.names)
    finish = tuple(map(len, program.code))
    known = {start: 0}
    queue = deque([start])
    # Indexing by discovery ID keeps graph labels and tie breaking stable.
    parents = [None]
    nodes = []
    edges = []
    omitted = 0
    terminals = {"deadlock": None, "complete": None}
    while queue:
        state = queue.popleft()
        node_id = known[state]
        status = "complete" if state == finish else "deadlock"
        missing = 0
        for child, event in transitions(program, state):
            status = "running"
            if child not in known:
                if len(known) == limit:
                    missing += 1
                    continue
                known[child] = len(known)
                parents.append((node_id, event))
                queue.append(child)
            edges.append({"from": node_id, "to": known[child], **event})
        nodes.append({"id": node_id, "pc": list(state), "status": status,
                      "omitted_edges": missing})
        omitted += missing
        if status in terminals and terminals[status] is None:
            events = []
            cursor = node_id
            while parents[cursor] is not None:
                cursor, event = parents[cursor]
                events.append(event)
            terminals[status] = {"format": "rendeztrace-witness-1", "program": program.digest(),
                                 "outcome": status, "events": events[::-1], "pc": list(state)}
    return {"search": "truncated" if omitted else "exhaustive", "limit": limit,
            "processes": list(program.names), "nodes": nodes, "edges": edges,
            "omitted_edges": omitted, "witnesses": terminals}


def heads(program, pc):
    return [(name, pos + 1, ops[pos]) for name, pos, ops in zip(program.names, pc, program.code)
            if pos < len(ops)]
