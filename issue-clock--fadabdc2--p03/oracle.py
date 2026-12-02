"""Exact Pareto frontier by exhaustive topological ordering (at most eight nodes)."""


def exact(graph, latencies, resources=None):
    n = len(graph)
    if n > 8:
        raise ValueError("exact mode supports up to 8 nodes")
    predecessors = [set(node["args"]) for node in graph]
    users = [{i for i in range(n) if v in predecessors[i]} for v in range(n)]
    latency = [latencies[node["op"]] for node in graph]
    resources = resources or {}
    reservations = [[(name, unit["gap"]) for name, unit in resources.items()
                     if node["op"] in unit["ops"]] for node in graph]
    finish = [0] * n
    observations = {}
    orders = 0

    def visit(prefix, issued, last, peak, maximum_finish, available):
        nonlocal orders
        if len(issued) == n:
            orders += 1
            observations.setdefault((maximum_finish, peak), list(prefix))
            return
        for i in range(n):
            if i in issued or not predecessors[i] <= issued:
                continue
            start = max(last + 1, max((finish[p] for p in predecessors[i]), default=0))
            next_available = available
            if reservations[i]:
                start = max(start, max(available.get(name, 0) for name, _ in reservations[i]))
                next_available = dict(available)
                for name, gap in reservations[i]:
                    next_available[name] = start + gap
            finish[i] = start + latency[i]
            after = issued | {i}
            live = sum(bool(users[v] - after) for v in after)
            prefix.append((i, start))
            visit(prefix, after, start, max(peak, live), max(maximum_finish, finish[i]), next_available)
            prefix.pop()

    visit([], set(), -1, 0, 0, {})
    points = []
    best_pressure = n + 1
    for (length, peak), trace in sorted(observations.items()):
        if peak < best_pressure:
            points.append({"makespan": length, "peak": peak, "trace": trace})
            best_pressure = peak
    return {"orders": orders, "frontier": points}


if __name__ == "__main__":
    # Independent roots followed by a long dependent sink. Three legal orders.
    graph = [{"op": "const", "args": []}, {"op": "const", "args": []},
             {"op": "mul", "args": [0, 0]}]
    result = exact(graph, {"const": 1, "mul": 4})
    assert result == {"orders": 3, "frontier": [
        {"makespan": 5, "peak": 1, "trace": [(0, 0), (2, 1), (1, 2)]}]}
    print("3 legal orders; fastest completion cycle 5; peak 1; final issue cycle 2")
