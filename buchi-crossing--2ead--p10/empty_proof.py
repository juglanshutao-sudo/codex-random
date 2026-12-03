"""Verify a proposed reachable SCC partition without running the SCC solver."""
from collections import defaultdict, deque


def checked_pairs(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field}: expected a list of state pairs")
    result = set()
    for pair in value:
        if (not isinstance(pair, (list, tuple)) or len(pair) != 2
                or any(not isinstance(s, str) for s in pair)):
            raise ValueError(f"{field}: malformed state pair")
        p = tuple(pair)
        if p in result:
            raise ValueError(f"{field}: duplicate pair {p!r}")
        result.add(p)
    return result


def source_closure(left, right):
    """Build unlabeled forward/reverse graphs independently; count labeled edges."""
    def outgoing(machine):
        by_state = defaultdict(dict)
        for (state, symbol), targets in machine.edges.items():
            by_state[state][symbol] = targets
        return by_state
    left_out, right_out = outgoing(left), outgoing(right)
    starts = {(l,r) for l in left.initial for r in right.initial}
    todo = list(starts)
    forward = {start: set() for start in starts}
    reverse = defaultdict(set)
    count = 0
    while todo:
        p = todo.pop()
        l, r = left_out[p[0]], right_out[p[1]]
        for symbol in l.keys() & r.keys():
            for destination_l in l[symbol]:
                for destination_r in r[symbol]:
                    q = (destination_l, destination_r)
                    count += 1
                    forward[p].add(q)
                    reverse[q].add(p)
                    if q not in forward:
                        todo.append(q)
                        forward[q] = set()
    return forward, reverse, count


def spans(graph, group):
    start = next(iter(group))
    reached, todo = {start}, [start]
    while todo:
        state = todo.pop()
        for successor in graph.get(state, ()):
            if successor in group and successor not in reached:
                reached.add(successor)
                todo.append(successor)
    return len(reached) == len(group)


def verify_empty(problem, report):
    """Prove each block strongly connected and its condensation acyclic."""
    _, left, right = problem
    expected_keys = {"verdict", "components", "reachable_states", "reachable_edges"}
    if (not isinstance(report, dict) or set(report) != expected_keys
            or report["verdict"] != "empty" or not isinstance(report["components"], list)):
        raise ValueError("expected an empty solve report with component list and reachability counts")
    groups, owner = [], {}
    component_keys = {"states", "left_marks", "right_marks", "cyclic", "excluded_by"}
    for index, item in enumerate(report["components"]):
        if not isinstance(item, dict) or set(item) != component_keys:
            raise ValueError(f"component {index + 1}: invalid component fields")
        group = checked_pairs(item["states"], "states")
        if not group or any(p in owner for p in group):
            raise ValueError(f"component {index + 1}: empty or overlaps another component")
        owner.update(dict.fromkeys(group, index))
        groups.append(group)

    forward, reverse, count = source_closure(left, right)
    missing = forward.keys() - owner.keys()
    if missing:
        raise ValueError(f"report omits reachable pair {min(missing)!r}")
    extra = owner.keys() - forward.keys()
    if extra:
        raise ValueError(f"report includes unreachable pair {min(extra)!r}")
    for name, expected in (("reachable_states", len(forward)), ("reachable_edges", count)):
        if type(report[name]) is not int or report[name] != expected:
            raise ValueError(f"{name}: expected {expected}")
    for i, (group, item) in enumerate(zip(groups, report["components"]), 1):
        if not (spans(forward, group) and spans(reverse, group)):
            raise ValueError(f"component {i} is not strongly connected")
        sample = next(iter(group))
        cyclic = len(group) > 1 or sample in forward[sample]
        reasons = set() if cyclic else {"no cycle"}
        if item["cyclic"] is not cyclic:
            raise ValueError(f"component {i}: cyclic flag disagrees with transitions")
        for column, (side, machine) in enumerate((("left", left), ("right", right))):
            key = f"{side}_marks"
            marks = {p for p in group if p[column] in machine.accepting}
            if marks != checked_pairs(item[key], key):
                raise ValueError(f"component {i}: {key} differs from the input")
            if not marks:
                reasons.add(f"no {side} acceptance")
        if not reasons:
            raise ValueError(f"component {i}: reachable accepting cycle contradicts empty verdict")
        declared = item["excluded_by"]
        if (not isinstance(declared, list) or not all(isinstance(x, str) for x in declared)
                or len(declared) != len(reasons) or set(declared) != reasons):
            raise ValueError(f"component {i}: incorrect exclusion reasons")

    # Strongly connected blocks are maximal exactly when the quotient is a DAG.
    quotient = [set() for _ in groups]
    indegree = [0] * len(groups)
    for state, targets in forward.items():
        source = owner[state]
        for target in targets:
            destination = owner[target]
            if source != destination and destination not in quotient[source]:
                quotient[source].add(destination)
                indegree[destination] += 1
    queue = deque(i for i, n in enumerate(indegree) if n == 0)
    processed = 0
    while queue:
        processed += 1
        for destination in quotient[queue.popleft()]:
            indegree[destination] -= 1
            if indegree[destination] == 0:
                queue.append(destination)
    if processed != len(groups):
        raise ValueError("components are not maximal: quotient contains a cycle")
