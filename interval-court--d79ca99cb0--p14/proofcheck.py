"""Verify case coverage and endpoint cycles. No solver, composition table or search import."""
from functools import lru_cache
from itertools import combinations, product
import hashlib
import json


# Fixed wire order for children of a split node.
ORDER = "p m o s d f eq fi di si oi mi pi".split()


def observed(a, b):
    x, y = a
    u, v = b
    if x == u:
        return "s" if y < v else "eq" if y == v else "si"
    if x < u:
        if y <= u:
            return "p" if y < u else "m"
        return "o" if y < v else "fi" if y == v else "di"
    if x >= v:
        return "pi" if x > v else "mi"
    return "d" if y < v else "f" if y == v else "oi"


@lru_cache(maxsize=1)
def sample_orders():
    # Four ranks realize every ordering of one pair's four endpoints.
    spans = list(combinations(range(4), 2))
    return {observed(a, b): a+b for a, b in product(spans, repeat=2)}


def edge_weight(points, allowed, u, v):
    orders = [sample_orders()[r] for r in allowed]
    result = -1
    # Shared intervals can map multiple source coordinates to the same vertex.
    for i, p in enumerate(points):
        for j, q in enumerate(points):
            if i != j and (u,v) == (p,q) and all(o[i] <= o[j] for o in orders):
                result = max(result, int(all(o[i] < o[j] for o in orders)))
    return result


def check(doc, certificate):
    """Return counts, raising ValueError with a location on malformed or false evidence."""
    digest = hashlib.sha256(json.dumps(doc, sort_keys=True, ensure_ascii=True,
                                      separators=(",", ":")).encode("ascii")).hexdigest()
    if not isinstance(certificate, dict) or certificate.get("format") != "interval-court/cases-1":
        raise ValueError("unrecognized certificate format")
    if certificate.get("network_sha256") != digest:
        raise ValueError("certificate is for a different network")
    nodes = certificate.get("nodes")
    if not isinstance(nodes, list):
        raise ValueError("certificate requires a node list")
    names = doc["intervals"]
    positions = {name: 2*i for i,name in enumerate(names)}
    rows = {}
    for row in doc["constraints"]:
        a, b = positions[row["left"]], positions[row["right"]]
        rows[row["id"]] = ((a,a+1,b,b+1), tuple(v for v in ORDER if v in row["allow"]))
    frontier = [{}]
    leaves = 0
    for index, node in enumerate(nodes):
        if not frontier or not isinstance(node, dict):
            raise ValueError(f"node {index}: unexpected node")
        decisions = frontier.pop()
        if set(node) == {"split"}:
            cid = node["split"]
            if not isinstance(cid, str) or cid not in rows or cid in decisions or len(rows[cid][1]) < 2:
                raise ValueError(f"node {index}: invalid split")
            frontier.extend({**decisions, cid: atom} for atom in reversed(rows[cid][1]))
            continue
        leaves += 1
        if set(node) == {"empty"}:
            cid = node["empty"]
            if not isinstance(cid, str) or cid not in rows or rows[cid][1]:
                raise ValueError(f"node {index}: claim is not empty")
            continue
        if set(node) != {"cycle"} or not isinstance(node["cycle"], list) or not node["cycle"]:
            raise ValueError(f"node {index}: expected nonempty cycle")
        first = previous = None
        strict = False
        for edge in node["cycle"]:
            if not isinstance(edge, list) or len(edge) != 3:
                raise ValueError(f"node {index}: malformed cycle edge")
            u, v, cid = edge
            if any(type(p) is not int or not 0 <= p < 2*len(names) for p in (u,v)):
                raise ValueError(f"node {index}: unknown endpoint")
            if previous is not None and previous != u:
                raise ValueError(f"node {index}: disconnected cycle")
            if first is None:
                first = u
            previous = v
            if cid is None:
                weight = 1 if u%2 == 0 and v == u+1 else -1
            elif isinstance(cid,str) and cid in rows:
                points, allowed = rows[cid]
                weight = edge_weight(points, (decisions[cid],) if cid in decisions else allowed, u,v)
            else:
                weight = -1
            if weight < 0:
                raise ValueError(f"node {index}: unsupported inequality {u} -> {v}")
            strict |= weight == 1
        if first != previous or not strict:
            raise ValueError(f"node {index}: cycle must close with a strict inequality")
    if frontier:
        raise ValueError("certificate ends with uncovered cases")
    return {"valid": True, "nodes": len(nodes), "contradictions": leaves}
