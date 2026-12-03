"""Construct finite case proofs using original claims and weighted endpoint orders."""
import hashlib
import json
from itertools import permutations

import allen


def fingerprint(doc):
    data = json.dumps(doc, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def indexed_claims(doc):
    offsets = {label: 2*i for i, label in enumerate(doc["intervals"])}
    rows = []
    for row in doc["constraints"]:
        left, right = offsets[row["left"]], offsets[row["right"]]
        ids = (left, left+1, right, right+1)
        options = tuple(allen.names(allen.label_mask(row["allow"])))
        rows.append((row["id"], ids, options))
    return rows


def graph_result(count, rows, decisions):
    """All inequalities are x[v] >= x[u] + weight, with weight in {0,1}."""
    edges = [(p, p+1, 1, None) for p in range(0, count, 2)]
    for cid, points, options in rows:
        allowed = (decisions[cid],) if cid in decisions else options
        if not allowed:
            return {"empty": cid}, None
        orders = [allen.ORDERS[allen.LABELS.index(label)] for label in allowed]
        for i, j in permutations(range(4), 2):
            if all(order[i] <= order[j] for order in orders):
                weight = int(all(order[i] < order[j] for order in orders))
                edges.append((points[i], points[j], weight, cid))
    ranks = [0] * count
    predecessor = [None] * count
    for _ in range(count):
        last = None
        for u, v, weight, cid in edges:
            if ranks[v] < ranks[u] + weight:
                ranks[v] = ranks[u] + weight
                predecessor[v] = (u, v, weight, cid)
                last = v
        if last is None:
            return None, list(zip(ranks[::2], ranks[1::2]))
    # Walk into the cycle, then collect the actual source of each inequality.
    for _ in range(count):
        last = predecessor[last][0]
    cycle = []
    point = last
    while True:
        u, v, _, cid = predecessor[point]
        cycle.append([u, v, cid])
        point = u
        if point == last:
            return {"cycle": cycle[::-1]}, None


def prove(doc, budget):
    allen.validate(doc)
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a nonnegative integer")
    labels = doc["intervals"]
    rows = indexed_claims(doc)
    order = sorted(rows, key=lambda r: len(r[2]))
    frontier = [{}]
    nodes = []
    status = {"budget": budget, "nodes": 0}
    while frontier:
        if status["nodes"] >= budget:
            return {"status": "unknown", "reason": "proof_node_budget", "search": status}
        decisions = frontier.pop()
        status["nodes"] += 1
        leaf, model = graph_result(2*len(labels), rows, decisions)
        if leaf is not None:
            nodes.append(leaf)
            continue
        for cid, points, options in order:
            a, b = points[0]//2, points[2]//2
            if allen.names(allen.relation(model[a], model[b]))[0] not in options:
                nodes.append({"split": cid})
                frontier.extend({**decisions, cid: atom} for atom in reversed(options))
                break
        else:
            return {"status": "sat", "model": dict(zip(labels, model)), "search": status}
    return {"status": "unsat", "search": status, "certificate": {
        "format": "interval-court/cases-1", "network_sha256": fingerprint(doc), "nodes": nodes}}
