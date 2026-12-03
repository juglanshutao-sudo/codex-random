"""Steady, fixed-demand, passive quadratic pipe networks. Units m and L/s."""
import math
from collections import deque
from decimal import Decimal
from fractions import Fraction

HEAD_TOL = 1e-8
FLOW_TOL = 1e-9
MAX_SWEEPS = 400


def identifier(value):
    if not isinstance(value, str) or not value or len(value) > 100 or not value.isprintable():
        raise ValueError("标识应为 1–100 个可打印字符")
    return value


def number(value, field):
    if type(value) not in (int, float, Decimal) or not (-100_000_000 <= value <= 100_000_000):
        raise ValueError(f"{field} 须为绝对值不超过 1e8 的有限数")
    if value != 0 and float(value) == 0:
        raise ValueError(f"{field} 太小，无法用浮点求解器表示")
    return float(value)


def validate(model):
    if not isinstance(model, dict) or not isinstance(model.get("nodes"), list) or not isinstance(model.get("edges"), list):
        raise ValueError("需要包含 nodes 和 edges 数组的 JSON 对象")
    if not (1 <= len(model["nodes"]) <= 64 and len(model["edges"]) <= 96):
        raise ValueError("课堂模式支持 1–64 个节点，最多 96 条边")
    nodes, edges = {}, {}
    for node in model["nodes"]:
        if not isinstance(node, dict) or set(node) not in ({"id", "head"}, {"id", "demand"}):
            raise ValueError("节点需要 id 及唯一一个边界字段 head 或 demand")
        key = identifier(node["id"])
        if key in nodes:
            raise ValueError(f"重复节点 {key}")
        field = "head" if "head" in node else "demand"
        nodes[key] = {**node, field: number(node[field], field)}
        if field == "demand":
            nodes[key]["exact_demand"] = Fraction(Decimal(str(node[field])))
    for edge in model["edges"]:
        if not isinstance(edge, dict) or set(edge) != {"id", "from", "to", "r"}:
            raise ValueError("管段需要 id/from/to/r")
        key = identifier(edge["id"])
        a, b = identifier(edge["from"]), identifier(edge["to"])
        if a not in nodes or b not in nodes or a == b or key in edges:
            raise ValueError(f"检查管段 {key} 的唯一标识、端点和自环")
        resistance = number(edge["r"], "r")
        if resistance < 1e-8:
            raise ValueError(f"{key} 的 r 须在 [1e-8, 1e8]")
        edges[key] = {**edge, "r": resistance}
    return nodes, edges


def adjacency(nodes, edges):
    graph = {v: [] for v in nodes}
    for key, edge in edges.items():
        a, b = edge["from"], edge["to"]
        graph[a].append((b, key, 1))
        graph[b].append((a, key, -1))
    return graph


def tree(graph, root):
    parent, queue = {root: None}, deque([root])
    while queue:
        a = queue.popleft()
        for b, key, sign in graph[a]:
            if b not in parent:
                parent[b] = (a, key, sign)
                queue.append(b)
    return parent


def route(parent, start, end):
    """Directed edge walk on a rooted tree, from start to end."""
    ancestors = {start: 0}
    upward = []
    while parent[start] is not None:
        start, key, sign = parent[start]
        upward.append((key, -sign))
        ancestors[start] = len(upward)
    downward = []
    while end not in ancestors:
        end, key, sign = parent[end]
        downward.append((key, sign))
    return upward[:ancestors[end]] + list(reversed(downward))


def basis(parent, edges):
    used = {step[1] for step in parent.values() if step}
    return [[(key, 1)] + route(parent, e["to"], e["from"])
            for key, e in edges.items() if key not in used]


def loss(resistance, flow):
    return resistance * flow * abs(flow)


def sweep(flows, edges, path, target):
    terms = [(edges[key]["r"], sign * flows[key]) for key, sign in path]

    def error(add):
        return math.fsum(loss(r, q + add) for r, q in terms) - target

    if error(0) == 0:
        return
    bound = max(abs(q) for _, q in terms) + math.sqrt(abs(target) / min(r for r, _ in terms)) + 1
    lo, hi = -bound, bound
    for _ in range(64):
        mid = (lo + hi) * 0.5
        residual = error(mid)
        if residual == 0 or mid == lo or mid == hi:
            break
        if residual < 0:
            lo = mid
        else:
            hi = mid
    for key, sign in path:
        flows[key] += sign * mid


def audit(nodes, edges, heads, flows, cycles):
    """Recompute balances from the candidate arrays and the original pipe laws."""
    incoming = {v: [] for v in nodes}
    pipes, balances, loops = [], [], []
    for key, e in edges.items():
        q = flows[key]
        h = loss(e["r"], q)
        a, b = e["from"], e["to"]
        incoming[a].append(-q)
        incoming[b].append(q)
        pipes.append({"id": key, "from": a, "to": b, "flow_L_s": q,
                      "loss_m": h, "law_error_m": heads[a] - heads[b] - h})
    for v, n in nodes.items():
        net = math.fsum(incoming[v])
        balances.append({"id": v, "head_m": heads[v], "net_in_L_s": net,
                         "demand_L_s": n.get("demand"),
                         "mass_error_L_s": net - n["demand"] if "demand" in n else None,
                         "reservoir_supply_L_s": -net if "head" in n else None,
                         "fixed_head_error_m": heads[v] - n["head"] if "head" in n else None})
    for path in cycles:
        steps = [{"edge": k, "sign": s, "drop_m": s * loss(edges[k]["r"], flows[k])} for k, s in path]
        loops.append({"steps": steps, "closure_m": math.fsum(x["drop_m"] for x in steps)})
    mass = max((abs(n["mass_error_L_s"] or 0) for n in balances), default=0.)
    energy = max([0.] + [abs(p["law_error_m"]) for p in pipes]
                 + [abs(x["closure_m"]) for x in loops]
                 + [abs(n["fixed_head_error_m"] or 0) for n in balances])
    return {"nodes": balances, "edges": pipes, "loops": loops,
            "max_mass_error_L_s": mass, "max_energy_error_m": energy,
            "passed": mass <= FLOW_TOL and energy <= HEAD_TOL}


def component(nodes, edges):
    anchors = [v for v in nodes if "head" in nodes[v]]
    root = (anchors or list(nodes))[0]
    net_demand = sum((n.get("exact_demand", 0) for n in nodes.values()), Fraction(0))
    info = {"members": list(nodes), "anchors": anchors, "total_demand_L_s": float(net_demand)}
    if not anchors and net_demand != 0:
        return dict(info, status="infeasible", reason="无定水头源且子网总需求非零")
    parent = tree(adjacency(nodes, edges), root)
    flows = dict.fromkeys(edges, 0.)
    for v, node in nodes.items():
        for k, s in route(parent, root, v):
            flows[k] += s * node.get("demand", 0)
    cycles = basis(parent, edges)
    equations = [(p, 0.) for p in cycles]
    root_head = nodes[root].get("head", 0.)
    equations.extend((route(parent, root, v), root_head - nodes[v]["head"]) for v in anchors[1:])
    for iteration in range(MAX_SWEEPS + 1):
        worst = max((abs(math.fsum(s * loss(edges[k]["r"], flows[k]) for k, s in p) - h)
                     for p, h in equations), default=0.)
        if worst <= HEAD_TOL / 16 or iteration == MAX_SWEEPS:
            break
        for path, target in equations:
            sweep(flows, edges, path, target)
    heads = {root: root_head}
    for v, step in parent.items():
        if step:
            a, k, s = step
            heads[v] = heads[a] - s * loss(edges[k]["r"], flows[k])
    report = audit(nodes, edges, heads, flows, cycles)
    status = "solved" if anchors else "relative"
    if not report["passed"]:
        status = "unconverged"
    return dict(info, status=status, sweeps=iteration, reference=root,
                head_basis="absolute" if anchors else "relative", **report)


def solve(model):
    nodes, edges = validate(model)
    graph = adjacency(nodes, edges)
    seen, parts = set(), []
    for v in nodes:
        if v in seen:
            continue
        group = tree(graph, v)
        seen.update(group)
        parts.append(component({u: nodes[u] for u in nodes if u in group},
                               {k: e for k, e in edges.items() if e["from"] in group}))
    return {"format": "loop-head/1", "disconnected": len(parts) > 1,
            "absolute_solution": all(x["status"] == "solved" for x in parts),
            "mass_tolerance_L_s": FLOW_TOL, "head_tolerance_m": HEAD_TOL,
            "components": parts}
