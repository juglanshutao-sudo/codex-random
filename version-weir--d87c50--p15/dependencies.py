"""Version-order constraints between committed transactions of a point-key trace."""

from collections import defaultdict, deque


def shortest_cycle(edges):
    """Return an ordered list of evidence edges for one shortest directed cycle."""
    outgoing = defaultdict(list)
    for edge in edges:
        outgoing[edge["before"]].append(edge)
    best = []
    for start in sorted(outgoing):
        queue = deque([(start, [])])
        seen = {start}
        while queue:
            node, path = queue.popleft()
            if best and len(path) + 1 >= len(best):
                continue
            for edge in outgoing.get(node, []):
                target = edge["after"]
                if target == start:
                    best = path + [edge]
                    break
                if target not in seen:
                    seen.add(target)
                    queue.append((target, path + [edge]))
    return best


def explain(run, orders):
    versions = run["versions"]
    commits = {e["tx"]: e["step"] for e in run["trace"] if e.get("status") == "committed"}
    edges = []
    successor = {}
    for key, chain in versions.items():
        for older, newer in zip(chain, chain[1:]):
            successor[key, older["version"]] = newer
            if older["writer"] is not None:
                edges.append({"kind": "ww", "key": key, "before": older["writer"],
                              "after": newer["writer"], "old_version": older["version"],
                              "new_version": newer["version"], "old_commit_step": commits[older["writer"]],
                              "new_commit_step": commits[newer["writer"]]})

    for e in run["trace"]:
        if e.get("source") != "committed" or e["tx"] not in commits:
            continue
        key, reader, writer = e["read"], e["tx"], e["writer"]
        witness = {"key": key, "read_step": e["step"], "read_version": e["version"]}
        if writer is not None:
            edges.append({**witness, "kind": "wr", "before": writer, "after": reader,
                          "write_step": commits[writer]})
        newer = successor.get((key, e["version"]))
        if newer and newer["writer"] != reader:
            edges.append({**witness, "kind": "rw", "before": reader, "after": newer["writer"],
                          "new_version": newer["version"], "write_step": commits[newer["writer"]]})

    compatible = []
    pairs = {(e["before"], e["after"]) for e in edges}
    for order in orders:
        position = {name: i for i, name in enumerate(order)}
        if all(position[a] < position[b] for a, b in pairs):
            compatible.append(order)
    return {"edges": edges, "cycle": shortest_cycle(edges), "compatible_serial_orders": compatible}


def describe_edge(edge):
    start = f"{edge['before']} → {edge['after']} on {edge['key']}"
    if edge["kind"] == "rw":
        return (f"{start}: read v{edge['read_version']} at step {edge['read_step']}, "
                f"next version v{edge['new_version']} committed at step {edge['write_step']}")
    if edge["kind"] == "wr":
        return (f"{start}: committed v{edge['read_version']} at step {edge['write_step']}, "
                f"read at step {edge['read_step']}")
    return (f"{start}: successive versions v{edge['old_version']} and v{edge['new_version']} "
            f"committed at steps {edge['old_commit_step']} and {edge['new_commit_step']}")
