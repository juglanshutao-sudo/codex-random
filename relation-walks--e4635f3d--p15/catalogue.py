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
        return {"edge": edge_id, "direction": direction, "from": src, "to": dst,
                "label": edge["label"], "source": edge.get("source")}

    def name(self, key):
        return self.nodes[key].get("name", key)


def issue(graph, start, expr):
    answers = query(graph, start, parse(expr))
    return {
        "schema": "relation-walks/2", "graph_sha256": graph.digest, "start": start, "expression": expr,
        "hits": [
            {"node": node, "name": graph.name(node), "length": len(path),
             "steps": [graph.step(key, sign) for key, sign in path]}
            for node, path in sorted(answers.items())
        ],
    }


def read_result(data):
    if not isinstance(data, dict) or data.get("schema") not in ("relation-walks/1", "relation-walks/2"):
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
            if data["schema"] == "relation-walks/2":
                if "source" not in step:
                    raise ValueError(f"{node}: missing certificate source field")
                if step["source"] is not None:
                    string(step["source"], f"{node} step source")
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
            expected = graph.step(step["edge"], step["direction"])
            if result["schema"] == "relation-walks/1":
                del expected["source"]
            if expected != step:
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


def with_sources(result, graph):
    """Enrich a verified old certificate from its original archive, without reissuing it."""
    read_result(result)
    if graph is None:
        return result
    replay(graph, result)
    return {**result, "schema": "relation-walks/2", "hits": [
        {**hit, "steps": [graph.step(s["edge"], s["direction"]) for s in hit["steps"]]}
        for hit in result["hits"]]}


def archive_edits(before_graph, after_graph, before, after):
    """Compare all catalogue records, with endpoint IDs for witnesses using each record."""
    def uses(result):
        nodes, edges = defaultdict(set), defaultdict(set)
        for hit in result["hits"]:
            endpoint = hit["node"]
            nodes[result["start"]].add(endpoint)
            for step in hit["steps"]:
                nodes[step["to"]].add(endpoint)
                edges[step["edge"]].add(endpoint)
        return nodes, edges

    old_usage, new_usage = uses(before), uses(after)
    edits = []
    for i, section in enumerate(("nodes", "edges")):
        left = getattr(before_graph, section)
        right = getattr(after_graph, section)
        for key in sorted(left.keys() | right.keys()):
            a, b = left.get(key, {}), right.get(key, {})
            fields = {}
            for field in sorted(a.keys() | b.keys()):
                if field in a and field in b and json.dumps(a[field], sort_keys=True) == json.dumps(b[field], sort_keys=True):
                    continue
                fields[field] = {side: obj[field] for side, obj in (("before", a), ("after", b)) if field in obj}
            if not fields:
                continue
            kind = "added" if key not in left else "removed" if key not in right else "changed"
            edits.append({"section": section, "id": key, "change": kind, "fields": fields,
                          "before_hits": sorted(old_usage[i][key]), "after_hits": sorted(new_usage[i][key])})
    return edits


def diff_report(old, new, before_graph=None, after_graph=None):
    old, new = with_sources(old, before_graph), with_sources(new, after_graph)
    if (old["start"], old["expression"]) != (new["start"], new["expression"]):
        raise ValueError("diff requires identical start and expression")
    source_known = old["schema"] == new["schema"] == "relation-walks/2"
    a, b = ({entry["node"]: entry for entry in item["hits"]} for item in (old, new))
    changes = []
    for node in sorted(a.keys() | b.keys()):
        left, right = a.get(node), b.get(node)
        reasons = []
        if left is None or right is None:
            kind = "added" if left is None else "removed"
        else:
            if left["name"] != right["name"]:
                reasons.append("name")
            routes = [[tuple(step[k] for k in ("edge", "direction", "label", "from", "to"))
                       for step in hit["steps"]] for hit in (left, right)]
            if routes[0] != routes[1]:
                reasons.append("route")
            if source_known:
                old_sources, new_sources = ({s["edge"]: s["source"] for s in hit["steps"]}
                                            for hit in (left, right))
                if any(old_sources[key] != new_sources[key] for key in old_sources.keys() & new_sources.keys()):
                    reasons.append("source")
            if not reasons:
                continue
            kind = "changed"
        changes.append({"node": node, "change": kind, "reasons": reasons, "before": left, "after": right})
    return {"start": old["start"], "expression": old["expression"],
            "before_graph_sha256": old["graph_sha256"], "after_graph_sha256": new["graph_sha256"],
            "same_graph": old["graph_sha256"] == new["graph_sha256"],
            "witness_sources_compared": source_known, "changes": changes,
            "counts": {kind: sum(change["change"] == kind for change in changes)
                       for kind in ("added", "removed", "changed")},
            "catalogue_edits": (archive_edits(before_graph, after_graph, old, new)
                                if before_graph is not None and after_graph is not None else None)}


def compare(old, new):
    return diff_report(old, new)["changes"]
