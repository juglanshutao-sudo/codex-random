"""Portable execution graph of exactly shared subtrees at the same clock tick."""
from model import Invalid, fields, SEMANTICS


def check_header(net, report):
    if (not isinstance(report, dict) or type(report.get("schema")) is not int or report["schema"] != 1
            or report.get("status") != "CONTROLLABLE"
            or report.get("network_sha256") != net.digest or report.get("semantics") != SEMANTICS):
        raise Invalid("need a CONTROLLABLE policy with matching network and semantics")


DONE = {"done": True}


def signals(value, names):
    if (not isinstance(value, list) or any(not isinstance(x, str) or x not in names for x in value)
            or len(value) != len(set(value))):
        raise Invalid("policy contains an invalid event set")
    return tuple(sorted(value))


def routes(node, net, tick):
    fields(node, ("tick", "branches"))
    if type(node["tick"]) is not int or node["tick"] != tick or not 0 <= tick <= net.h:
        raise Invalid("policy decision tick mismatch")
    if not isinstance(node["branches"], list) or not node["branches"]:
        raise Invalid("expected nonempty observation branches")
    options = {}
    for b in node["branches"]:
        fields(b, ("observe", "act", "next"))
        obs = signals(b["observe"], net.events)
        if obs in options:
            raise Invalid("ambiguous observation branch")
        options[obs] = (signals(b["act"], net.controls), b["next"])
    return options


def is_done(node):
    return isinstance(node, dict) and set(node) == {"done"} and node["done"] is True


def compact(net, report):
    check_header(net, report)
    if "policy" not in report or "policy_graph" in report:
        raise Invalid("compact requires a tree-format policy")
    nodes, interned, count = [dict(DONE)], {}, 0

    def visit(node, t):
        nonlocal count
        count += 1
        if t == net.h + 1:
            if not is_done(node):
                raise Invalid("missing terminal at horizon")
            return 0
        edges = []
        for obs, (act, child) in sorted(routes(node, net, t).items()):
            edges.append((obs, act, visit(child, t + 1)))
        key = (t, tuple(edges))
        if key not in interned:
            interned[key] = len(nodes)
            nodes.append({"tick": t, "branches": [{"observe": list(o), "act": list(a), "next": target}
                                                  for o, a, target in edges]})
        return interned[key]

    root = visit(report["policy"], 0)
    return {"schema": 1, "semantics": report["semantics"], "status": "CONTROLLABLE",
            "network_sha256": net.digest, "policy_graph": {"root": root, "nodes": nodes},
            "compression": {"tree_nodes_including_terminals": count, "graph_nodes_including_terminal": len(nodes)}}


class Program:
    """Load an execution artifact once; graph nodes use direct observation lookups."""
    def __init__(self, net, report):
        check_header(net, report)
        self.digest = net.digest
        self.net = net
        self.graph = None
        if ("policy" in report) == ("policy_graph" in report):
            raise Invalid("expected exactly one policy representation")
        if "policy" in report:
            self.root = report["policy"]
            return
        graph = report["policy_graph"]
        fields(graph, ("root", "nodes"))
        records = graph["nodes"]
        if not isinstance(records, list) or not records or not is_done(records[0]):
            raise Invalid("graph must begin with a terminal at index 0")
        self.graph = [None]
        for index, node in enumerate(records[1:], 1):
            if not isinstance(node, dict):
                raise Invalid("invalid graph node")
            tick = node.get("tick")
            options = routes(node, net, tick)
            for _, child in options.values():
                if type(child) is not int or not 0 <= child < index:
                    raise Invalid("forward, cyclic or missing graph reference")
                if child == 0:
                    if tick != net.h:
                        raise Invalid("premature graph terminal")
                elif self.graph[child][0] != tick + 1:
                    raise Invalid("graph edge must advance one tick")
            self.graph.append((tick, options))
        self.root = graph["root"]
        if (type(self.root) is not int or not 0 < self.root < len(records)
                or self.graph[self.root][0] != 0):
            raise Invalid("invalid graph root")
        reachable = {self.root}
        for index in range(self.root, 0, -1):
            if index in reachable:
                reachable.update(child for _, child in self.graph[index][1].values())
        if len(reachable) != len(records):
            raise Invalid("unreachable graph record")

    def step(self, ref, tick, observation):
        if self.graph is None:
            options = routes(ref, self.net, tick)
        else:
            node = self.graph[ref]
            if node is None or node[0] != tick:
                raise Invalid("unexpected graph clock")
            options = node[1]
        key = tuple(observation)
        if key not in options:
            raise Invalid(f"tick {tick}: observation absent from policy")
        act, target = options[key]
        return list(act), target

    def finished(self, ref):
        return is_done(ref) if self.graph is None else ref == 0
