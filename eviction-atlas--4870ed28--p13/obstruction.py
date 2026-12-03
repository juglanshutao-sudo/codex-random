"""Extract or verify an edge-minimal obstruction in a two-choice multigraph."""
from collections import defaultdict, deque

from check import check_component, shape, verify
from data import fingerprint, instance, require


def extract(obj, report, mode="optimal"):
    verified = verify(obj, report, mode)
    failure = report["failure"]
    require(failure is not None, "成功报告没有超容分量")
    _, edges = instance(obj)
    names = set(failure["component"]["keys"])
    incident = defaultdict(set)
    degree = defaultdict(int)
    for key in names:
        for slot in edges[key]:
            incident[slot].add(key)
            degree[slot] += 1
    leaves = deque(slot for slot in degree if degree[slot] == 1)
    while leaves:
        leaf = leaves.popleft()
        key, = incident[leaf]
        names.remove(key)
        for slot in edges[key]:
            incident[slot].remove(key)
            degree[slot] -= 1
            if degree[slot] == 1:
                leaves.append(slot)
    return {"format": "eviction-core/1", "input_sha256": report["input_sha256"],
            "at_key": verified["failure"], "keys": sorted(names),
            "slots": sorted(s for s, d in degree.items() if d), "deficit": 1}


def check_core(obj, proof):
    _, edges = instance(obj)
    shape(proof, "format", "input_sha256", "at_key", "keys", "slots", "deficit")
    require(proof["format"] == "eviction-core/1" and proof["input_sha256"] == fingerprint(obj),
            "核心格式或输入指纹不匹配")
    stop, keys = proof["at_key"], proof["keys"]
    require(type(stop) is str and stop in edges, "核心的边界键无效")
    require(type(keys) is list and all(type(k) is str for k in keys), "核心键列表无效")
    selected = set(keys)
    prefix_edges = {}
    for k, endpoints in edges.items():
        if k in selected:
            prefix_edges[k] = endpoints
        if k == stop:
            break
    # Here closure is checked only among claimed keys. Pruned tree edges may
    # legitimately touch a core vertex. Each key must still be in the prefix.
    witness = {field: proof[field] for field in ("keys", "slots", "deficit")}
    check_component(witness, stop, prefix_edges)
    require(proof["deficit"] == 1, "极小核心的缺额必须为 1")
    degree = defaultdict(int)
    for endpoints in prefix_edges.values():
        for s in endpoints:
            degree[s] += 1
    require(all(d >= 2 for d in degree.values()), "检测到叶边，见证仍可缩小")
    return {"verified": True, "at_key": stop, "keys": len(keys), "slots": len(degree),
            "deficit": 1, "edge_minimal": True}
