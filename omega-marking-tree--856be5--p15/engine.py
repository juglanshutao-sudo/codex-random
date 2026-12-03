"""Ancestor-only Karp–Miller tree. IDs follow breadth-first model transition order."""
from collections import deque
from model import OMEGA, digest, with_targets


def below(left, right):
    return all(b == OMEGA or (a != OMEGA and a <= b) for a, b in zip(left, right))


def fire(mark, transition):
    return [OMEGA if x == OMEGA else x - i + o
            for x, i, o in zip(mark, transition["pre"], transition["post"])]


def lineage(nodes, index):
    ancestors = []
    while index is not None:
        ancestors.append(index)
        index = nodes[index]["parent"]
    return ancestors


def accelerate(raw, nodes, ancestors):
    current = raw.copy()
    steps = []
    while True:
        changed = False
        for a in ancestors:
            base = nodes[a]["mark"]
            if not below(base, current):
                continue
            grow = [j for j, x in enumerate(current) if x != OMEGA and x > base[j]]
            if grow:
                steps.append({"ancestor": a, "places": grow})
                for j in grow:
                    current[j] = OMEGA
                changed = True
        if not changed:
            return current, steps


def tree(net, limit):
    start = net["initial"]
    nodes = [dict(parent=None, via=None, raw=start, mark=start, accelerations=[], repeat=None, missing=[])]
    for index, node in enumerate(nodes):
        if node["repeat"] is not None:
            continue
        ancestors = lineage(nodes, index)
        for t in net["transitions"]:
            if not below(t["pre"], node["mark"]):
                continue
            if len(nodes) == limit:
                node["missing"].append(t["name"])
                continue
            raw = fire(node["mark"], t)
            mark, steps = accelerate(raw, nodes, ancestors)
            repeat = next((a for a in ancestors if nodes[a]["mark"] == mark), None)
            nodes.append(dict(parent=index, via=t["name"], raw=raw, mark=mark,
                              accelerations=steps, repeat=repeat, missing=[]))
    return nodes


def sample(net, targets, budget):
    """Bounded ordinary BFS over finite markings. Each hit is a positive proof."""
    if not budget or not targets:
        return {}
    start = tuple(net["initial"])
    pred = {start: None}
    queue = deque([start])
    found = {}
    remaining = set(targets)
    while queue and remaining:
        m = queue.popleft()
        hits = {t for t in remaining if below(t, m)}
        if hits:
            path = []
            state = m
            while pred[state] is not None:
                state, move = pred[state]
                path.append(move)
            for t in hits:
                found[t] = {"trace": list(reversed(path)), "final": list(m)}
            remaining -= hits
        if len(pred) >= budget or not remaining:
            continue
        for trans in net["transitions"]:
            if below(trans["pre"], m):
                nxt = tuple(fire(m, trans))
                if nxt not in pred:
                    pred[nxt] = (m, trans["name"])
                    queue.append(nxt)
                    if len(pred) == budget:
                        break
    return found


def analyze(net, limit, witness_budget):
    if type(limit) is not int or limit < 1 or type(witness_budget) is not int or witness_budget < 0:
        raise ValueError("nodes must be positive and witness states nonnegative")
    return describe(net, tree(net, limit), limit, witness_budget)


def requery(net, cert, targets, witness_budget):
    # Verify all provenance, edges, accelerations and existing concrete witnesses first.
    from check import verify
    verify(net, cert)
    queried_net = with_targets(net, targets)
    traces = [{"trace": [], "final": net["initial"]}]
    traces.extend(q["witness"] for q in cert["queries"] if q["witness"] is not None)
    return describe(queried_net, cert["nodes"], cert["node_budget"], witness_budget, traces)


def describe(net, nodes, limit, witness_budget, traces=()):
    if type(witness_budget) is not int or witness_budget < 0:
        raise ValueError("witness states must be nonnegative")
    complete = not any(n["missing"] for n in nodes)
    queries = []
    for target in net["targets"]:
        hit = next((i for i, n in enumerate(nodes) if below(target, n["mark"])), None)
        cached = next((w for w in traces if below(target, w["final"])), None)
        status = "covered" if hit is not None or cached is not None else ("uncoverable" if complete else "unknown")
        queries.append(dict(target=target, status=status, node=hit, witness=cached))
    pending = [tuple(q["target"]) for q in queries if q["status"] != "uncoverable" and q["witness"] is None]
    examples = sample(net, pending, witness_budget)
    for q in queries:
        if q["witness"] is None:
            q["witness"] = examples.get(tuple(q["target"]))
        if q["witness"] is not None:
            q["status"] = "covered"
    places = []
    for p, name in enumerate(net["places"]):
        hit = next((i for i, node in enumerate(nodes) if node["mark"][p] == OMEGA), None)
        status = "unbounded" if hit is not None else ("bounded" if complete else "unknown")
        bound = max(n["mark"][p] for n in nodes) if status == "bounded" else None
        places.append(dict(place=name, status=status, maximum=bound, omega_node=hit))
    return dict(format="omega-tree/1", model_sha256=digest(net), node_budget=limit,
                complete=complete, nodes=nodes, queries=queries, places=places)
