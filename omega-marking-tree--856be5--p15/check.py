"""Proof checker. Run as a separate process. No solver imports."""
import argparse
import json
import sys
from model import Invalid, OMEGA, digest, fields, read_json, validate, with_targets


def require(test, message):
    if not test:
        raise Invalid(message)


def exact(actual, expected, where):
    # JSON Booleans compare equal to integers in Python. Preserve their types.
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise Invalid(f"{where}: expected {expected!r}, received {actual!r}")


def enough(value, lower):
    if value == OMEGA:
        return True
    return lower != OMEGA and value >= lower


def advance(m, t):
    result = []
    for value, take, put in zip(m, t["pre"], t["post"]):
        if value == OMEGA:
            result.append(OMEGA)
        elif value < take:
            return None
        else:
            result.append(value + put - take)
    return result


def growth(ancestor, current):
    if any(not enough(now, old) for now, old in zip(current, ancestor)):
        return []
    return [k for k, (old, now) in enumerate(zip(ancestor, current)) if now != OMEGA and now != old]


def verify(net, cert):
    validate(net)
    fields(cert, ["format", "model_sha256", "node_budget", "complete", "nodes", "queries", "places"], "certificate")
    exact(cert["format"], "omega-tree/1", "format")
    exact(cert["model_sha256"], digest(net), "input digest")
    nodes = cert["nodes"]
    limit = cert["node_budget"]
    require(type(limit) is int and limit > 0 and type(nodes) is list and 1 <= len(nodes) <= limit,
            "invalid tree size or budget")
    by_name = {t["name"]: t for t in net["transitions"]}
    edges = [set() for _ in nodes]
    for i, n in enumerate(nodes):
        loc = f"nodes[{i}]"
        fields(n, ["parent", "via", "raw", "mark", "accelerations", "repeat", "missing"], loc)
        require(type(n["missing"]) is list and all(type(s) is str for s in n["missing"]), loc + ".missing")
        require(type(n["accelerations"]) is list, loc + ".accelerations")
        ancestors = []
        parent = n["parent"]
        if i == 0:
            exact(parent, None, "root.parent")
            exact(n["via"], None, "root.via")
            current = net["initial"].copy()
        else:
            require(type(parent) is int and 0 <= parent < i, loc + ": parent must be an earlier node")
            via = n["via"]
            require(type(via) is str and via in by_name and via not in edges[parent], loc + ": invalid/duplicate edge")
            edges[parent].add(via)
            current = advance(nodes[parent]["mark"], by_name[via])
            require(current is not None, loc + ": disabled transition")
            a = parent
            while a is not None:
                ancestors.append(a)
                a = nodes[a]["parent"]
        exact(n["raw"], current, loc + ".raw")
        for step in n["accelerations"]:
            fields(step, ["ancestor", "places"], loc + ".accelerations[]")
            a = step["ancestor"]
            require(type(a) is int and a in ancestors, loc + ": acceleration outside ancestor chain")
            positions = growth(nodes[a]["mark"], current)
            require(positions, loc + ": acceleration without strict finite growth")
            exact(step["places"], positions, loc + ": accelerated coordinates")
            for j in positions:
                current[j] = OMEGA
        require(not any(growth(nodes[a]["mark"], current) for a in ancestors), loc + ": acceleration incomplete")
        exact(n["mark"], current, loc + ".mark")
        nearest = next((a for a in ancestors if nodes[a]["mark"] == current), None)
        exact(n["repeat"], nearest, loc + ".repeat")
    for i, n in enumerate(nodes):
        enabled = {s for s, t in by_name.items() if advance(n["mark"], t) is not None}
        expected = set() if n["repeat"] is not None else enabled
        missing = set(n["missing"])
        require(len(missing) == len(n["missing"]) and edges[i].isdisjoint(missing) and
                (edges[i] | missing) == expected, f"nodes[{i}]: enabled branches mismatch")
        require(not missing or len(nodes) == limit, f"nodes[{i}]: open branch before budget")
    complete = all(not n["missing"] for n in nodes)
    exact(cert["complete"], complete, "complete")
    queries = cert["queries"]
    require(type(queries) is list and len(queries) == len(net["targets"]), "queries: wrong count")
    traces = 0
    for i, (query, target) in enumerate(zip(queries, net["targets"])):
        loc = f"queries[{i}]"
        fields(query, ["target", "status", "node", "witness"], loc)
        exact(query["target"], target, loc + ".target")
        first = next((j for j, n in enumerate(nodes) if all(enough(x, y) for x, y in zip(n["mark"], target))), None)
        exact(query["node"], first, loc + ".node")
        witness = query["witness"]
        if witness is not None:
            fields(witness, ["trace", "final"], loc + ".witness")
            require(type(witness["trace"]) is list, loc + ": expected witness trace")
            state = net["initial"]
            for s in witness["trace"]:
                require(type(s) is str and s in by_name, loc + ": unknown witness transition")
                state = advance(state, by_name[s])
                require(state is not None, loc + ": disabled witness transition")
            exact(witness["final"], state, loc + ".witness.final")
            require(all(x >= y for x, y in zip(state, target)), loc + ": trace falls below target")
            require(first is not None or not complete, loc + ": witness contradicts complete tree")
            traces += 1
        status = "covered" if first is not None or witness is not None else ("uncoverable" if complete else "unknown")
        exact(query["status"], status, loc + ".status")
    expected_places = []
    for j, place in enumerate(net["places"]):
        labels = [n["mark"][j] for n in nodes]
        if OMEGA in labels:
            status, maximum, origin = "unbounded", None, labels.index(OMEGA)
        else:
            status, maximum, origin = ("bounded", max(labels), None) if complete else ("unknown", None, None)
        expected_places.append(dict(place=place, status=status, maximum=maximum, omega_node=origin))
    exact(cert["places"], expected_places, "place conclusions")
    return {"verified": True, "complete": complete, "nodes_checked": len(nodes),
            "edges_checked": len(nodes) - 1, "accelerations_checked": sum(len(n["accelerations"]) for n in nodes),
            "traces_replayed": traces, "open_edges": sum(len(n["missing"]) for n in nodes)}


def main():
    parser = argparse.ArgumentParser(description="Independently verify an omega-tree/1 certificate against the input model.")
    parser.add_argument("model")
    parser.add_argument("certificate")
    parser.add_argument("--targets", metavar="FILE", help="check claims against this JSON array of targets")
    args = parser.parse_args()
    try:
        net = read_json(args.model)
        validate(net)
        if args.targets:
            net = with_targets(net, read_json(args.targets))
        print(json.dumps(verify(net, read_json(args.certificate)), indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
