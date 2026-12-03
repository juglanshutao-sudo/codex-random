"""Catalogue JSON schema, materialized traversal steps, and portable certificates."""
import hashlib
import json
import re
from collections import defaultdict

from engine import query
from oracle import accepts, distances, reachable
from pathlang import parse


def string(value, context):
    if not isinstance(value, str) or not value.strip() or any(not c.isprintable() for c in value):
        raise ValueError(f"{context}: expected nonempty printable text")
    return value


def objects(value, context):
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise ValueError(f"{context}: expected an array of objects")
    return value


class Graph:
    def __init__(self, data):
        if not isinstance(data, dict):
            raise ValueError("graph: expected an object with nodes and edges")
        self.nodes = {}
        self.edges = {}
        self.adjacency = defaultdict(list)
        for item in objects(data.get("nodes"), "nodes"):
            key = string(item.get("id"), "node id")
            if key in self.nodes:
                raise ValueError(f"duplicate node id: {key}")
            string(item.get("name", key), f"node {key} name")
            self.nodes[key] = item
        for edge in objects(data.get("edges"), "edges"):
            key = string(edge.get("id"), "edge id")
            if key in self.edges:
                raise ValueError(f"duplicate edge id: {key}")
            label = string(edge.get("label"), f"edge {key} label")
            src = string(edge.get("from"), f"edge {key} from")
            dst = string(edge.get("to"), f"edge {key} to")
            if src not in self.nodes or dst not in self.nodes:
                raise ValueError(f"edge {key}: unknown endpoint {src} -> {dst}")
            if "source" in edge:
                string(edge["source"], f"edge {key} source")
            self.edges[key] = edge
            self.adjacency[src, label, "+"].append((key, dst))
            self.adjacency[dst, label, "-"].append((key, src))
        for adj in self.adjacency.values():
            adj.sort()
        canonical = [[table[key] for key in sorted(table)] for table in (self.nodes, self.edges)]
        payload = json.dumps(canonical, sort_keys=True, separators=(",", ":"), allow_nan=False)
        self.digest = hashlib.sha256(payload.encode("ascii")).hexdigest()

    def step(self, edge_id, direction):
        if edge_id not in self.edges:
            raise ValueError(f"missing edge: {edge_id}")
        edge = self.edges[edge_id]
        src, dst = edge["from"], edge["to"]
        if direction == "-":
            src, dst = dst, src
        return {"edge": edge_id, "direction": direction, "from": src, "to": dst, "label": edge["label"]}

    def name(self, key):
        return self.nodes[key].get("name", key)


def issue(graph, start, expr):
    answers = query(graph, start, parse(expr))
    return {
        "schema": "relation-walks/1", "graph_sha256": graph.digest, "start": start, "expression": expr,
        "hits": [
            {"node": node, "name": graph.name(node), "length": len(path),
             "steps": [graph.step(key, sign) for key, sign in path]}
            for node, path in sorted(answers.items())
        ],
    }


def read_result(data):
    if not isinstance(data, dict) or data.get("schema") != "relation-walks/1":
        raise ValueError("unsupported result schema")
    digest = data.get("graph_sha256")
    if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("invalid graph digest")
    string(data.get("start"), "result start")
    parse(data.get("expression"))
    seen = set()
    for hit in objects(data.get("hits"), "hits"):
        node = string(hit.get("node"), "hit node")
        string(hit.get("name"), "hit name")
        if node in seen:
            raise ValueError(f"duplicate result endpoint: {node}")
        seen.add(node)
        steps = objects(hit.get("steps"), f"{node} steps")
        if type(hit.get("length")) is not int or hit["length"] != len(steps):
            raise ValueError(f"{node}: length disagrees with steps")
        current = data["start"]
        for step in steps:
            for field in ("edge", "from", "to", "label"):
                string(step.get(field), f"{node} step {field}")
            if step.get("direction") not in ("+", "-") or step["from"] != current:
                raise ValueError(f"{node}: broken direction or continuity at {step['edge']}")
            current = step["to"]
        if current != node:
            raise ValueError(f"{node}: witness ends at {current}")
    return data


def replay(graph, result, audit=False):
    read_result(result)
    if result["graph_sha256"] != graph.digest:
        raise ValueError("graph fingerprint differs; select the matching snapshot or rerun query")
    tree = parse(result["expression"])
    if result["start"] not in graph.nodes:
        raise ValueError("unknown result start")
    for hit in result["hits"]:
        node = hit["node"]
        if node not in graph.nodes or hit["name"] != graph.name(node):
            raise ValueError(f"{node}: unknown endpoint or changed name")
        word = []
        for step in hit["steps"]:
            if graph.step(step["edge"], step["direction"]) != step:
                raise ValueError(f"{node}: catalogue disagrees with step {step['edge']}")
            word.append((step["label"], step["direction"]))
        if not accepts(tree, word):
            raise ValueError(f"{node}: signed labels rejected by expression")
    if audit:
        actual = {hit["node"]: hit["length"] for hit in result["hits"]}
        if actual.keys() != reachable(graph, tree)[result["start"]]:
            raise ValueError("independent Boolean matrix disagrees with endpoint set")
        if actual != distances(graph, tree)[result["start"]]:
            raise ValueError("independent matrix disagrees with endpoints or minimum lengths")
    return len(result["hits"])


def compare(old, new):
    for item in (old, new):
        read_result(item)
    if (old["start"], old["expression"]) != (new["start"], new["expression"]):
        raise ValueError("diff requires identical start and expression")
    a, b = ({entry["node"]: entry for entry in item["hits"]} for item in (old, new))
    changes = []
    for node in sorted(a.keys() | b.keys()):
        if a.get(node) == b.get(node):
            continue
        kind = "added" if node not in a else "removed" if node not in b else "changed"
        changes.append({"node": node, "change": kind, "before": a.get(node), "after": b.get(node)})
    return changes
