#!/usr/bin/env python3
"""Reduce an explicit interaction net and emit resolved graph edits as JSON."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,95}\Z")
MAX_INPUT = 2_000_000


class InputError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InputError(message)


def obj(value, location):
    require(isinstance(value, dict), f"{location} must be an object")
    return value


def array(value, location):
    require(isinstance(value, list), f"{location} must be an array")
    return value


def names(values, location):
    for name in values:
        require(isinstance(name, str) and IDENT.fullmatch(name), f"{location}: invalid name {name!r}")


def fields(value, required, optional, location):
    obj(value, location)
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    require(not missing, f"{location}: missing fields {sorted(missing)}")
    require(not extra, f"{location}: unknown fields {sorted(extra)}")


def unique_object(pairs):
    value = {}
    for k, v in pairs:
        require(k not in value, f"duplicate object key {k!r}")
        value[k] = v
    return value


def read_json(path):
    with path.open("rb") as source:
        data = source.read(MAX_INPUT + 1)
    require(len(data) <= MAX_INPUT, "file exceeds 2 MB limit")
    return json.loads(data, object_pairs_hook=unique_object)


def node_ports(nodes, agents, location):
    obj(nodes, location)
    names(nodes, location)
    ends = set()
    for node, kind in nodes.items():
        require(isinstance(kind, str) and kind in agents, f"{location}: unknown kind {kind!r}")
        ends.update(f"{node}:{i}" for i in range(agents[kind]+1))
    return ends


def matching(value, expected, location):
    seen = set()
    wires = []
    for index, edge in enumerate(array(value, location)):
        job = f"{location}[{index}]"
        require(isinstance(edge, list) and len(edge) == 2, f"{job}: expected two ends")
        for port in edge:
            require(isinstance(port, str) and port in expected, f"{job}: unknown port {port!r}")
            require(port not in seen, f"{job}: port {port!r} is used twice")
            seen.add(port)
        wires.append(tuple(sorted(edge)))
    missing = expected - seen
    require(not missing, f"{location}: unwired ports {sorted(missing)[:5]}")
    return sorted(wires)


def validate(data):
    fields(data, ("agents", "rules", "net"), (), "input")
    agents = obj(data["agents"], "agents")
    names(agents, "agents")
    for kind, n in agents.items():
        require(type(n) is int and 0 <= n <= 64, f"arity of {kind} must be 0..64")
    rules = {}
    for index, rule in enumerate(array(data["rules"], "rules")):
        location = f"rules[{index}]"
        fields(rule, ("pair", "nodes", "wires"), (), location)
        pair = array(rule["pair"], location + ".pair")
        require(len(pair) == 2 and all(isinstance(x, str) and x in agents for x in pair),
                f"{location}: pair requires two known agent kinds")
        left, right = pair
        require(left != right, f"{location}: rule kinds must differ")
        key = tuple(sorted(pair))
        require(key not in rules, f"{location}: ambiguous rule for {key}")
        ends = node_ports(rule["nodes"], agents, location + ".nodes")
        require(not {"L", "R"} & rule["nodes"].keys(), f"{location}: L and R are reserved in rules")
        for label, kind in zip(("L", "R"), pair):
            ends.update(f"{label}:{i}" for i in range(1, agents[kind]+1))
        wires = matching(rule["wires"], ends, location + ".wires")
        rules[key] = {**rule, "wires": wires}
    net = data["net"]
    fields(net, ("nodes", "interface", "wires"), ("loops",), "net")
    ends = node_ports(net["nodes"], agents, "net.nodes")
    boundary = array(net["interface"], "net.interface")
    names(boundary, "net.interface")
    require(len(set(boundary)) == len(boundary), "net.interface: duplicate name")
    ends.update("@" + label for label in boundary)
    wires = matching(net["wires"], ends, "net.wires")
    loops = net.get("loops", 0)
    require(type(loops) is int and loops >= 0, "net.loops must be a nonnegative integer")
    return rules, {"nodes": dict(net["nodes"]), "interface": list(boundary),
                   "wires": wires, "loops": loops}


def principal_pairs(net, rules):
    ready, unmatched = [], []
    for a, b in net["wires"]:
        if a.endswith(":0") and b.endswith(":0"):
            x, y = sorted((a[:-2], b[:-2]))
            kinds = [net["nodes"][x], net["nodes"][y]]
            key = tuple(sorted(kinds))
            if key in rules:
                ready.append((x, y, rules[key]))
            else:
                unmatched.append([x, y])
    ready.sort(key=lambda pair: pair[:2])
    return ready, sorted(unmatched)


def collapse(parts, cutpoints):
    """The union of two matchings consists of paths and isolated cycles."""
    neighbors = defaultdict(list)
    for a, b in parts:
        neighbors[a].append(b)
        neighbors[b].append(a)
    unseen = set(neighbors)
    wires = []
    circles = 0
    while unseen:
        stack = [next(iter(unseen))]
        ends = []
        while stack:
            vertex = stack.pop()
            if vertex not in unseen:
                continue
            unseen.remove(vertex)
            if vertex not in cutpoints:
                ends.append(vertex)
            stack.extend(neighbors[vertex])
        if len(ends) == 2:
            wires.append(tuple(sorted(ends)))
        elif not ends:
            circles += 1
        else:
            raise RuntimeError("invalid interface composition")
    return sorted(wires), circles


def edit(net, x, y, rule, number):
    nodes = net["nodes"]
    if nodes[x] != rule["pair"][0]:
        x, y = y, x
    removed = {x: nodes[x], y: nodes[y]}
    mapping = {"L": x, "R": y}
    added = {}
    # Including the retired IDs keeps edits independently replayable.
    for index, (label, kind) in enumerate(sorted(rule["nodes"].items())):
        base = f"g{number}_{index}"
        fresh = base
        suffix = 0
        while fresh in nodes or fresh in added:
            suffix += 1
            fresh = f"{base}_{suffix}"
        mapping[label] = fresh
        added[fresh] = kind
    removed_wires, parts, cutpoints = [], [], set()
    for a, b in net["wires"]:
        touched = [end for end in (a, b) if end.partition(":")[0] in removed]
        if touched:
            removed_wires.append((a, b))
            if not all(end.endswith(":0") for end in touched):
                parts.append((a, b))
                cutpoints.update(touched)
    for a, b in rule["wires"]:
        resolved = []
        for end in (a, b):
            name, ix = end.split(":")
            resolved.append(mapping[name] + ":" + ix)
        parts.append(resolved)
    added_wires, loops = collapse(parts, cutpoints)
    return {"step": number, "pair": [x, y], "rule": rule["pair"], "removed_nodes": removed,
            "added_nodes": added, "removed_wires": removed_wires,
            "added_wires": added_wires, "new_loops": loops}


def apply(net, delta):
    for node in delta["removed_nodes"]:
        del net["nodes"][node]
    net["nodes"].update(delta["added_nodes"])
    wires = set(net["wires"]) - set(delta["removed_wires"])
    wires.update(delta["added_wires"])
    net["wires"] = sorted(wires)
    net["loops"] += delta["new_loops"]


def run(data, strategy, max_steps, max_nodes):
    rules, net = validate(data)
    trace = []
    while True:
        ready, unmatched = principal_pairs(net, rules)
        if len(net["nodes"]) > max_nodes:
            status = "node-limit"
        elif not ready:
            status = "stuck" if unmatched else "normal"
        elif len(trace) >= max_steps:
            status = "step-limit"
        else:
            x, y, rule = ready[0 if strategy == "left" else -1]
            if len(net["nodes"]) - 2 + len(rule["nodes"]) <= max_nodes:
                delta = edit(net, x, y, rule, len(trace)+1)
                apply(net, delta)
                trace.append(delta)
                continue
            status = "node-limit"
        break
    return {"status": status, "strategy": strategy, "steps": len(trace), "net": net,
            "ready": [[x, y] for x, y, _ in ready], "unmatched": unmatched, "trace": trace}


def bounded(high):
    def parse(value):
        number = int(value)
        if not 0 <= number <= high:
            raise argparse.ArgumentTypeError(f"must be 0..{high}")
        return number
    return parse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON file containing agents, rules and net")
    parser.add_argument("--strategy", choices=["left", "right"], default="left")
    parser.add_argument("--steps", type=bounded(10000), default=256)
    parser.add_argument("--nodes", type=bounded(20000), default=4096)
    args = parser.parse_args()
    try:
        result = run(read_json(args.input), args.strategy, args.steps, args.nodes)
    except (ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
