"""FIFO exploration with an explicit closed-graph test and checked certificates."""

from .model import check_number
from .replay import verify


def explore(net, *, target=None, max_states=10000, max_depth=None):
    check_number(max_states, 1, "max_states")
    if max_depth is not None:
        check_number(max_depth, 0, "max_depth")
    target_state = None if target is None else net.marking(target, "target")
    states = [net.initial]
    ids = {net.initial: 0}
    depths = [0]
    parents = [None]
    nodes, edges = [], []
    omissions = {"depth": 0, "states": 0}
    first_deadlock = None
    # Appending to this indexed FIFO preserves input order for ties.
    index = 0
    while index < len(states):
        state = states[index]
        depth = depths[index]
        omitted = {"depth": 0, "states": 0}
        enabled_count = 0
        for t, rule in enumerate(net.rules):
            successor = net.fire(state, t)
            if successor is None:
                continue
            enabled_count += 1
            dest = ids.get(successor)
            if dest is None:
                limit = None
                if max_depth is not None and depth >= max_depth:
                    limit = "depth"
                elif len(states) >= max_states:
                    limit = "states"
                if limit:
                    omitted[limit] += 1
                    omissions[limit] += 1
                    continue
                dest = len(states)
                ids[successor] = dest
                states.append(successor)
                depths.append(depth + 1)
                parents.append((index, rule.name))
            edges.append({"from": index, "via": rule.name, "to": dest})
        deadlock = enabled_count == 0
        nodes.append({"id": index, "marking": list(state), "depth": depth, "deadlock": deadlock,
                      "enabled_count": enabled_count, "omitted": omitted})
        if deadlock and first_deadlock is None:
            first_deadlock = index
        index += 1

    complete = not any(omissions.values())

    def result(kind, dest):
        if dest is None:
            return {"verdict": "absent" if complete else "unknown", "witness": None}
        steps, markings = [], [list(states[dest])]
        while parents[dest] is not None:
            dest, name = parents[dest]
            steps.append(name)
            markings.append(list(states[dest]))
        witness = {"steps": steps[::-1], "markings": markings[::-1]}
        verify(net.data, witness, kind, target_state)
        return {"verdict": "found", "witness": witness}

    return {
        "format": "tokenreach/1", "model": net.data,
        "query": {"target": target, "max_states": max_states, "max_depth": max_depth},
        "complete": complete, "omissions": omissions, "nodes": nodes, "edges": edges,
        "deadlock": result("deadlock", first_deadlock),
        "target": None if target_state is None else result("target", ids.get(target_state)),
    }
