#!/usr/bin/env python3
"""Reduce an explicit interaction net and emit resolved graph edits as JSON."""
import argparse
import copy
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

from inspection import add_observations, explain_paths, render

IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,95}\Z")
MAX_INPUT = 2_000_000
MAX_RECEIPT = 64_000_000
MAX_TRACE = 4_000_000
FORMAT = "port-redex/2"
ABSENT = object()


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


def read_json(path, limit=MAX_INPUT):
    with path.open("rb") as source:
        data = source.read(limit + 1)
    require(len(data) <= limit, f"file exceeds {limit} byte limit")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)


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


def edit(net, x, y, rule, number, explain=False):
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
    context_length = len(parts)
    for a, b in rule["wires"]:
        resolved = []
        for end in (a, b):
            name, ix = end.split(":")
            resolved.append(mapping[name] + ":" + ix)
        parts.append(resolved)
    if explain:
        return {"pair": [x, y], "rule": rule["pair"], "binding": mapping,
                "paths": explain_paths(parts, context_length)}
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


def canonical(value):
    # JSON distinguishes booleans and integers; Python's ordinary equality does not.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def check_claim(actual, expected, label):
    require(canonical(actual) == canonical(expected), f"{label}: recorded value disagrees")


def decision(net, rules, strategy, limits, count, trace_size, trace_limit=MAX_TRACE):
    ready, unmatched = principal_pairs(net, rules)
    next_edit = None
    if len(net["nodes"]) > limits["nodes"]:
        status = "node-limit"
    elif not ready:
        status = "stuck" if unmatched else "normal"
    elif count >= limits["steps"]:
        status = "step-limit"
    else:
        x, y, rule = ready[0 if strategy == "left" else -1]
        if len(net["nodes"]) - 2 + len(rule["nodes"]) > limits["nodes"]:
            status = "node-limit"
        else:
            next_edit = edit(net, x, y, rule, count + 1)
            new_size = trace_size + len(canonical(next_edit))
            if trace_limit is not None and new_size > trace_limit:
                status, next_edit = "trace-limit", None
            else:
                status, trace_size = "running", new_size
    return status, next_edit, [[x, y] for x, y, _ in ready], unmatched, trace_size


def run(data, strategy, max_steps, max_nodes):
    rules, net = validate(data)
    limits = {"steps": max_steps, "nodes": max_nodes}
    trace, size = [], 0
    while True:
        status, delta, ready, unmatched, size = decision(
            net, rules, strategy, limits, len(trace), size)
        if delta is None:
            break
        apply(net, delta)
        trace.append(delta)
    return {"format": FORMAT, "input": data, "limits": limits,
            "status": status, "strategy": strategy, "steps": len(trace), "net": net,
            "ready": ready, "unmatched": unmatched, "trace": trace}


def verify(receipt, source=ABSENT, old_steps=None, old_nodes=None, at=None, inspect=False, port=None):
    common = ("status", "strategy", "steps", "net", "ready", "unmatched", "trace")
    obj(receipt, "receipt")
    if "format" in receipt:
        fields(receipt, (*common, "format", "input", "limits"), (), "receipt")
        require(receipt["format"] == FORMAT, "unknown receipt format")
        if source is not ABSENT:
            check_claim(source, receipt["input"], "original input")
        source = receipt["input"]
        limits = receipt["limits"]
        require(old_steps is None and old_nodes is None, "new receipts already contain limits")
    else:
        fields(receipt, common, (), "legacy receipt")
        require(source is not ABSENT, "V1 receipts need --input ORIGINAL.json")
        limits = {"steps": 256 if old_steps is None else old_steps,
                  "nodes": 4096 if old_nodes is None else old_nodes}
    require(len(canonical(source)) <= MAX_INPUT, "embedded source exceeds input limit")
    fields(limits, ("steps", "nodes"), (), "limits")
    for k, high in (("steps", 10000), ("nodes", 20000)):
        require(type(limits[k]) is int and 0 <= limits[k] <= high, f"invalid {k} budget")
    rules, net = validate(source)
    strategy = receipt["strategy"]
    require(strategy in ("left", "right"), "unknown strategy")
    trace = array(receipt["trace"], "trace")
    require(len(trace) <= 10000, "too many trace entries")
    if at is None:
        at = len(trace)
    require(0 <= at <= len(trace), f"frame must be 0..{len(trace)}")
    snapshot = None
    size = 0
    trace_limit = MAX_TRACE if "format" in receipt else None
    for index in range(len(trace) + 1):
        status, delta, ready, unmatched, size = decision(net, rules, strategy, limits, index, size, trace_limit)
        if index == at:
            snapshot = {"frame": index, "net": copy.deepcopy(net), "ready": ready,
                        "unmatched": unmatched, "status": status}
        if index == len(trace):
            require(delta is None, f"step {index + 1}: trace ends before next enabled rewrite")
            break
        label = f"step {index + 1}"
        require(delta is not None, f"{label}: rewrite after {status}")
        saved = trace[index]
        fields(saved, delta, (), label)
        for key, value in delta.items():
            check_claim(saved[key], value, f"{label}.{key}")
        # Apply the verified, recorded edit. Its endpoints were independently derived
        # above from the current net and the user-supplied local rule.
        apply(net, {**saved, "added_wires": list(map(tuple, saved["added_wires"])),
                    "removed_wires": list(map(tuple, saved["removed_wires"]))})
    for key, value in (("net", net), ("status", status), ("steps", len(trace)),
                       ("ready", ready), ("unmatched", unmatched)):
        check_claim(receipt[key], value, "final." + key)
    snapshot["verified_steps"] = len(trace)
    snapshot["final_status"] = status
    if inspect:
        selected = snapshot["net"]
        snapshot["next_rewrite"] = None
        if snapshot["status"] == "running":
            options, _ = principal_pairs(selected, rules)
            x, y, rule = options[0 if strategy == "left" else -1]
            snapshot["next_rewrite"] = edit(selected, x, y, rule, at + 1, explain=True)
        add_observations(snapshot, source["agents"], port)
    return snapshot


def bounded(high):
    def parse(value):
        number = int(value)
        if not 0 <= number <= high:
            raise argparse.ArgumentTypeError(f"must be 0..{high}")
        return number
    return parse


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    is_replay = command in ("replay", "inspect")
    if is_replay:
        parser = argparse.ArgumentParser(prog=f"port_redex.py {command}",
            description="Verify recorded edits and terminal claims against original rules.")
        parser.add_argument("receipt", type=Path)
        parser.add_argument("--input", type=Path, help="original input (required for a V1 trace)")
        parser.add_argument("--steps", type=bounded(10000), help="original V1 step limit")
        parser.add_argument("--nodes", type=bounded(20000), help="original V1 node limit")
        parser.add_argument("--at", type=bounded(10000), help="return the graph after N steps")
        if command == "inspect":
            parser.add_argument("--port", help="probe an endpoint in the selected frame")
            parser.add_argument("--text", action="store_true", help="print the annotated wiring walk")
        args = parser.parse_args(sys.argv[2:])
    else:
        parser = argparse.ArgumentParser(description=__doc__, epilog="Verify: replay RECEIPT. Explore: inspect RECEIPT --at N --text.")
        parser.add_argument("input", type=Path, help="JSON file containing agents, rules and net")
        parser.add_argument("--strategy", choices=["left", "right"], default="left")
        parser.add_argument("--steps", type=bounded(10000), default=256)
        parser.add_argument("--nodes", type=bounded(20000), default=4096)
        args = parser.parse_args()
    try:
        if is_replay:
            source = read_json(args.input) if args.input else ABSENT
            result = verify(read_json(args.receipt, MAX_RECEIPT), source, args.steps, args.nodes,
                            args.at, command == "inspect", getattr(args, "port", None))
            if command == "inspect" and args.text:
                print(render(result))
                return 0
        else:
            result = run(read_json(args.input), args.strategy, args.steps, args.nodes)
        encoded = json.dumps(result, ensure_ascii=False, indent=2)
        if len(encoded.encode("utf-8")) + 1 > MAX_RECEIPT:
            encoded = canonical(result)
        require(len(encoded.encode("utf-8")) + 1 <= MAX_RECEIPT, "output exceeds receipt size limit")
        print(encoded)
    except (ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
