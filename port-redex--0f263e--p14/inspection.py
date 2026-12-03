"""Explain the individual wire segments joined by one local interaction."""


def explain_paths(segments, context_length):
    # Keep edge IDs: two identical endpoint pairs can form a two-edge circle.
    adjacent = {}
    for index, (a, b) in enumerate(segments):
        adjacent.setdefault(a, []).append((index, b))
        adjacent.setdefault(b, []).append((index, a))
    used = set()
    paths = []
    # A degree-one terminal gives each path an orientation. The remaining
    # components are circles and start at their smallest cutpoint.
    for start in sorted(adjacent, key=lambda v: (len(adjacent[v]) != 1, v)):
        current = start
        legs = []
        while True:
            option = next(((idx, end) for idx, end in adjacent[current] if idx not in used), None)
            if option is None:
                break
            idx, end = option
            used.add(idx)
            legs.append({"from": current, "via": "context" if idx < context_length else "rule",
                         "to": end})
            current = end
        if legs:
            paths.append({"endpoints": [] if current == start else [start, current], "segments": legs})
    return paths


def boundary_value(start, agents, net, peers):
    visited = set()
    count = 0
    tip = peers[start]
    while not tip.startswith("@"):
        node, port = tip.split(":")
        kind = net["nodes"][node]
        if node in visited:
            return {"state": "cycle", "successors": count, "tip": tip}
        visited.add(node)
        if port == "0" and kind == "Z" and agents[kind] == 0:
            return {"state": "number", "successors": count, "tip": tip}
        if port != "0" or kind != "S" or agents[kind] != 1:
            return {"state": "pending", "successors": count, "tip": tip, "kind": kind}
        count += 1
        tip = peers[node + ":1"]
    return {"state": "interface", "successors": count, "tip": tip}


def add_observations(frame, agents, port):
    net = frame["net"]
    peers = {a: b for wire in net["wires"] for a, b in (wire, wire[::-1])}
    frame["outputs"] = {name: boundary_value("@" + name, agents, net, peers)
                        for name in net["interface"]}
    if port is not None:
        if port not in peers:
            raise ValueError(f"frame {frame['frame']}: unknown port {port!r}")
        frame["probe"] = {"port": port, "peer": peers[port]}
        node = peers[port].partition(":")[0]
        if node in net["nodes"]:
            kind = net["nodes"][node]
            frame["probe"].update(kind=kind, ports={
                str(i): peers[f"{node}:{i}"] for i in range(agents[kind]+1)})


def render(frame):
    lines = [f"frame {frame['frame']}/{frame['verified_steps']} | {frame['status']} | "
             f"{len(frame['net']['nodes'])} nodes | {frame['net']['loops']} wire circles"]
    for name, result in frame["outputs"].items():
        lines.append(f"  @{name}: {result['successors']} S, {result['state']} at {result['tip']}")
    if "probe" in frame:
        probe = frame["probe"]
        lines.append(f"  probe {probe['port']} <-> {probe['peer']}")
        for port, peer in probe.get("ports", {}).items():
            lines.append(f"    port {port} <-> {peer}")
    rewrite = frame["next_rewrite"]
    if rewrite is not None:
        lines.append("next: " + " >< ".join(rewrite["pair"]) + " by " + "/".join(rewrite["rule"]))
        lines.append("  bindings: " + ", ".join(f"{k}={v}" for k,v in rewrite["binding"].items()))
        for path in rewrite["paths"]:
            text = path["segments"][0]["from"]
            for leg in path["segments"]:
                text += f" --{leg['via']}--> {leg['to']}"
            lines.append(("  wire: " if path["endpoints"] else "  circle: ") + text)
    elif frame["ready"]:
        lines.append("  reducible pairs at the limit: " + ", ".join("/".join(p) for p in frame["ready"]))
    if frame["unmatched"]:
        lines.append("  pairs without a rule: " + ", ".join("/".join(p) for p in frame["unmatched"]))
    return "\n".join(lines)
