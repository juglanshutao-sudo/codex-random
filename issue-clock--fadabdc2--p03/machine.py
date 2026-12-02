"""Single-issue arithmetic machine and deterministic scheduling policies."""

MIXED = {"const": 1, "add": 1, "xor": 1, "mul": 4}
UNIT = dict.fromkeys(MIXED, 1)
POLICIES = ("source", "ready", "critical", "pressure")


def validate(graph, latencies, budget):
    if not isinstance(graph, list) or not graph:
        raise ValueError("nodes must be a nonempty list in original topological order")
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a nonnegative integer")
    if not isinstance(latencies, dict) or set(latencies) != set(MIXED):
        raise ValueError("latencies must specify const, add, xor, and mul")
    if any(type(t) is not int or t < 1 for t in latencies.values()):
        raise ValueError("latencies must be positive integers")
    for i, node in enumerate(graph):
        if not isinstance(node, dict) or not isinstance(node.get("op"), str) or node["op"] not in MIXED:
            raise ValueError(f"node {i}: unknown operation")
        args = node.get("args")
        arity = 0 if node["op"] == "const" else 2
        if not isinstance(args, list) or len(args) != arity:
            raise ValueError(f"node {i}: expected {arity} operands")
        if any(type(p) is not int or not 0 <= p < i for p in args):
            raise ValueError(f"node {i}: operands must reference earlier nodes")
        if node["op"] == "const" and type(node.get("value")) is not int:
            raise ValueError(f"node {i}: expected integer value")


def structure(graph, latencies):
    users = [set() for _ in graph]
    for i, node in enumerate(graph):
        for p in node["args"]:
            users[p].add(i)
    height = [latencies[node["op"]] for node in graph]
    for i in reversed(range(len(graph))):
        height[i] += max((height[u] for u in users[i]), default=0)
    return users, height


def schedule(graph, latencies, budget, policy):
    if policy not in POLICIES:
        raise ValueError(f"bad policy {policy!r}")
    users, height = structure(graph, latencies)
    remaining = [len(u) for u in users]
    pending = set(range(len(graph)))
    finish = {}
    live = 0
    cycle = 0
    trace = []
    while pending:
        candidates = [min(pending)] if policy == "source" else sorted(pending)
        release = {i: max((finish[p] for p in graph[i]["args"]), default=0)
                   for i in candidates if all(p in finish for p in graph[i]["args"])}
        cycle = max(cycle, min(release.values()))
        ready = [i for i in candidates if i in release and release[i] <= cycle]

        def projected(i):
            final_reads = sum(remaining[p] == 1 for p in set(graph[i]["args"]))
            return live - final_reads + bool(users[i])

        if policy == "critical":
            selected = min(ready, key=lambda i: (-height[i], i))
        elif policy == "pressure":
            selected = min(ready, key=lambda i: (max(0, projected(i) - budget), -height[i], i))
        else:
            selected = ready[0]
        live = projected(selected)
        for p in set(graph[selected]["args"]):
            remaining[p] -= 1
        trace.append((selected, cycle))
        finish[selected] = cycle + latencies[graph[selected]["op"]]
        pending.remove(selected)
        cycle += 1
    return trace
