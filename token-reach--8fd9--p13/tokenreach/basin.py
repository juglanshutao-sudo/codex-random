"""Deadlock basins over a finite graph, retaining local certainty at a search cut."""

from collections import deque
import json

from .model import Invalid, Net, check_number, fields
from .replay import attempt
from .search import explore


def reverse_paths(predecessors, seeds):
    """One shortest forward edge toward a seed from each reverse-reachable state."""
    toward = {node: None for node in seeds}
    queue = deque(toward)
    while queue:
        node = queue.popleft()
        for edge in predecessors[node]:
            prev = edge["from"]
            if prev not in toward:
                toward[prev] = edge
                queue.append(prev)
    return toward


def chain(nodes, start, edges):
    return {"steps": [e["via"] for e in edges],
            "markings": [nodes[start]["marking"]] + [nodes[e["to"]]["marking"] for e in edges]}


def analyze(nodes, edges, at):
    check_number(at, 0, "at")
    if at >= len(nodes):
        raise Invalid("起点编号超出已纳入的标识范围")
    outgoing = [[] for _ in nodes]
    incoming = [[] for _ in nodes]
    for edge in edges:
        outgoing[edge["from"]].append(edge)
        incoming[edge["to"]].append(edge)

    to_dead = reverse_paths(incoming, (n["id"] for n in nodes if n["deadlock"]))
    to_cut = reverse_paths(incoming, (n["id"] for n in nodes if any(n["omitted"].values())))
    # Repeatedly remove states with no remaining successor. A survivor can run forever.
    degree = [len(choices) for choices in outgoing]
    sinks = deque(i for i, d in enumerate(degree) if d == 0)
    while sinks:
        node = sinks.popleft()
        for edge in incoming[node]:
            prev = edge["from"]
            degree[prev] -= 1
            if degree[prev] == 0:
                sinks.append(prev)

    rows = []
    for i in range(len(nodes)):
        can_die = i in to_dead
        can_loop = degree[i] > 0
        open_region = i in to_cut
        if can_die and can_loop:
            category = "escapable"
        elif open_region:
            category = "unknown"
        elif can_die:
            category = "inevitable"
        else:
            category = "safe"
        rows.append({"class": category, "can_deadlock": True if can_die else (None if open_region else False),
                     "can_run_forever": True if can_loop else (None if open_region else False),
                     "can_reach_cut": open_region})
    deadpath = None
    if at in to_dead:
        path = []
        current = at
        while to_dead[current] is not None:
            edge = to_dead[current]
            path.append(edge)
            current = edge["to"]
        deadpath = chain(nodes, at, path)
    lasso = None
    if degree[at] > 0:
        seen, path = {}, []
        current = at
        while current not in seen:
            seen[current] = len(path)
            edge = next(edge for edge in outgoing[current] if degree[edge["to"]] > 0)
            path.append(edge)
            current = edge["to"]
        split = seen[current]
        lasso = {"prefix": chain(nodes, at, path[:split]),
                 "cycle": chain(nodes, current, path[split:])}
    return {"states": rows, "deadlock_path": deadpath, "avoid_lasso": lasso}


def build_basin(net, *, max_states=10000, max_depth=None, at=0):
    graph = explore(net, max_states=max_states, max_depth=max_depth)
    report = {key: graph[key] for key in ("model", "nodes", "edges", "omissions", "complete")}
    report.update(format="tokenreach-basin/1", at=at, limits={"max_states": max_states, "max_depth": max_depth})
    report["analysis"] = analyze(report["nodes"], report["edges"], at)
    return report


def expect(actual, expected, label):
    # JSON comparison keeps booleans distinct from integers when auditing an external file.
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise Invalid(f"报告核对失败，{label}")


def inspect_graph(doc, net):
    nodes = doc["nodes"]
    if not isinstance(nodes, list) or not nodes:
        raise Invalid("图缺少初始标识")
    limit = doc["limits"]
    fields(limit, {"max_states", "max_depth"}, {}, "limits")
    maximum = check_number(limit["max_states"], 1, "max_states")
    depth_limit = limit["max_depth"]
    if depth_limit is not None:
        check_number(depth_limit, 0, "max_depth")
    if len(nodes) > maximum:
        raise Invalid("图中标识数超过预算")
    indices = {}
    for i, n in enumerate(nodes):
        fields(n, {"id", "marking", "depth", "deadlock", "enabled_count", "omitted"}, {}, "node")
        expect(n["id"], i, "标识编号")
        vector = n["marking"]
        if not isinstance(vector, list) or len(vector) != len(net.places):
            raise Invalid("标识维数错误")
        state = net.marking(dict(zip(net.places, vector)), "marking")
        if state in indices:
            raise Invalid("标识重复")
        indices[state] = i
    expect(nodes[0]["marking"], list(net.initial), "初始标识")
    # Recompute the entire induced relation using named-place arithmetic. Also
    # rediscover depths from the initial state; the submitted depths are untrusted.
    queue = deque([0])
    depths = {0: 0}
    edges = []
    totals = {"depth": 0, "states": 0}
    while queue:
        i = queue.popleft()
        n = nodes[i]
        depth = depths[i]
        if depth_limit is not None and depth > depth_limit:
            raise Invalid("已纳入标识超出深度上限")
        named = dict(zip(net.places, n["marking"]))
        omitted = {"depth": 0, "states": 0}
        enabled = 0
        for rule in net.data["transitions"]:
            after, _ = attempt(net.data, named, rule)
            if after is None:
                continue
            enabled += 1
            dest = indices.get(tuple(after[p] for p in net.places))
            if dest is not None:
                edges.append({"from": i, "via": rule["id"], "to": dest})
                if dest not in depths:
                    if dest != len(depths):
                        raise Invalid("标识编号与首次发现次序不符")
                    depths[dest] = depth + 1
                    queue.append(dest)
            elif depth_limit is not None and depth == depth_limit:
                omitted["depth"] += 1
            elif len(depths) == maximum:
                omitted["states"] += 1
            else:
                raise Invalid("预算有余但遗漏了后继")
        expect(n["depth"], depth, f"节点 {i} 的深度")
        expect(n["enabled_count"], enabled, f"节点 {i} 的使能数")
        expect(n["deadlock"], enabled == 0, f"节点 {i} 的死锁标记")
        expect(n["omitted"], omitted, f"节点 {i} 的截断数")
        for reason in totals:
            totals[reason] += omitted[reason]
    if len(depths) != len(nodes):
        raise Invalid("报告含初始标识不可达的节点")
    expect(doc["edges"], edges, "有标签的触发边")
    expect(doc["omissions"], totals, "遗漏总数")
    expect(doc["complete"], not any(totals.values()), "闭合性")


def check_walk(net, start, path):
    """Check every supplied step from an arbitrary admitted state."""
    steps, states = path["steps"], path["markings"]
    if len(states) != len(steps) + 1:
        raise Invalid("路径标识数量错误")
    expect(states[0], start, "路径起点")
    marking = dict(zip(net.places, start))
    for i, name in enumerate(steps, start=1):
        rule = net.data["transitions"][net.by_name[name]]
        after, problem = attempt(net.data, marking, rule)
        if problem is not None:
            raise Invalid(f"第 {i} 步无法触发，{problem}")
        expect(states[i], [after[p] for p in net.places], f"路径第 {i} 步")
        marking = after
    return marking


def check_basin(doc):
    fields(doc, {"format", "model", "nodes", "edges", "omissions", "complete", "at",
                 "limits", "analysis"}, {}, "死锁区域报告")
    expect(doc["format"], "tokenreach-basin/1", "报告格式")
    net = Net.load(doc["model"])
    inspect_graph(doc, net)
    expected = analyze(doc["nodes"], doc["edges"], doc["at"])
    expect(doc["analysis"], expected, "区域分类或证明路径")
    start = doc["nodes"][doc["at"]]["marking"]
    deadpath = doc["analysis"]["deadlock_path"]
    if deadpath is not None:
        end = check_walk(net, start, deadpath)
        if any(attempt(net.data, end, rule)[0] is not None for rule in net.data["transitions"]):
            raise Invalid("死锁路径终点仍可触发")
    lasso = doc["analysis"]["avoid_lasso"]
    if lasso is not None:
        entry = check_walk(net, start, lasso["prefix"])
        cycle = lasso["cycle"]
        end = check_walk(net, [entry[p] for p in net.places], cycle)
        if not cycle["steps"] or entry != end:
            raise Invalid("循环段应非空并返回入口标识")
