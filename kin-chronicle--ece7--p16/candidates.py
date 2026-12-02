"""Extremal assignments in a DAG of <= relations and unions of date intervals."""
from collections import deque
from graphlib import TopologicalSorter

from gedread import ordinal


def model_domains(events, domains, edges):
    predecessors = {n: [] for n in events}
    successors = {n: [] for n in events}
    order = TopologicalSorter()
    for n in events:
        order.add(n)
    for i, e in enumerate(edges):
        order.add(e.right, e.left)
        predecessors[e.right].append((e.left, i))
        successors[e.left].append((e.right, i))
    nodes = list(order.static_order())
    earliest = choose_bounds(nodes, predecessors, domains, False)
    latest = choose_bounds(reversed(nodes), successors, domains, True)
    return earliest, latest


def choose_bounds(nodes, incoming, domains, backwards):
    """Earliest compatible point, or latest in the reverse pass.

    A neighbor already in contradiction cannot provide a date witness. Its own
    failure remains recorded. Other incoming bounds are still necessary.
    """
    states = {}
    for node in nodes:
        given = [(states[n]["bound"], n, i) for n, i in incoming[node]
                 if states[n]["bound"] is not None]
        threshold, via, edge = ((max if not backwards else min)(given)
                                if given else (None, None, None))
        compatible = []
        excluded = []
        for j, (lo, hi) in enumerate(domains[node]):
            if backwards:
                if threshold is not None and lo is not None and lo > threshold:
                    excluded.append(j)
                    continue
                points = [p for p in (threshold, hi) if p is not None]
                compatible.append(min(points) if points else None)
            else:
                if threshold is not None and hi is not None and hi < threshold:
                    excluded.append(j)
                    continue
                points = [p for p in (threshold, lo) if p is not None]
                compatible.append(max(points) if points else None)
        bound = None
        if compatible and None not in compatible:
            bound = (max if backwards else min)(compatible)
        states[node] = dict(bound=bound, threshold=threshold, via=via,
                            edge=edge, excluded=excluded, failed=not compatible)
    return states


def forward_witness(target, states, events):
    """Only include predecessor evidence needed for this extremum."""
    steps = deque()
    while target is not None:
        state = states[target]
        # A bound implied directly by every local claim needs no earlier witness.
        need_parent = bool(state["excluded"]) or (
            state["edge"] is not None and state["threshold"] == state["bound"])
        edge = state["edge"] if need_parent else None
        steps.appendleft({"event": target, "edge": edge,
                          "earliest": ordinal(state["bound"]),
                          "required": ordinal(state["threshold"]) if need_parent else None,
                          "excluded": state["excluded"],
                          "date_lines": [c["date_line"] or c["event_line"]
                                         for c in events[target]["assertions"]]})
        target = state["via"] if need_parent else None
    return list(steps)


def analyze_candidates(events, domains, edges, classic_conflicts):
    early, late = model_domains(events, domains, edges)
    classic_targets = {c["target"] for c in classic_conflicts}
    additional = []
    for node, event in events.items():
        bottom, top = early[node], late[node]
        if len(event["assertions"]) > 1:
            event["candidate_windows"] = []
            for j, (lo, hi) in enumerate(domains[node]):
                lower = [v for v in (lo, bottom["threshold"]) if v is not None]
                upper = [v for v in (hi, top["threshold"]) if v is not None]
                left, right = max(lower, default=None), min(upper, default=None)
                fits = left is None or right is None or left <= right
                event["candidate_windows"].append({
                    "claim": j, "fits": fits, "lower": ordinal(left), "upper": ordinal(right),
                    "later_than_successors": (lo is not None and top["threshold"] is not None
                                              and lo > top["threshold"]),
                    "required_lower": ordinal(bottom["threshold"]), "required_upper": ordinal(top["threshold"]),
                    "early_edge": bottom["edge"], "late_edge": top["edge"]})
        if not bottom["failed"] or node in classic_targets:
            continue
        steps = forward_witness(node, early, events)
        path = [s["edge"] for s in steps if s["edge"] is not None]
        additional.append({"kind": "candidate-exhaustion", "target": node, "steps": steps,
                           "path": path, "scope": "family-model" if any(
                               edges[i].rule == "birth-family" for i in path) else "individual"})
    return additional
