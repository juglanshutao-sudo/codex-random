"""Steady, fixed-demand, passive quadratic pipe networks. Units m and L/s."""
import math
from collections import deque
from decimal import Decimal, localcontext
from fractions import Fraction


def rational(value):
    return Fraction(Decimal(str(value)))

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
        nodes[key]["exact_" + field] = rational(node[field])
    for edge in model["edges"]:
        if not isinstance(edge, dict) or set(edge) != {"id", "from", "to", "r"}:
            raise ValueError("管段需要 id/from/to/r")
        key = identifier(edge["id"])
        a, b = identifier(edge["from"]), identifier(edge["to"])
        if a not in nodes or b not in nodes or a == b or key in edges:
            raise ValueError(f"检查管段 {key} 的唯一标识、端点和自环")
        resistance = number(edge["r"], "r")
        if Decimal(str(edge["r"])) < Decimal("1e-8"):
            raise ValueError(f"{key} 的 r 须在 [1e-8, 1e8]")
        edges[key] = {**edge, "r": resistance, "exact_r": rational(edge["r"])}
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
    bound = max(abs(q) for _, q in terms) + math.sqrt(abs(target)) / math.sqrt(min(r for r, _ in terms))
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
    incoming = dict.fromkeys(nodes, Fraction())
    exact_heads = {v: rational(h) for v,h in heads.items()}
    signed_drops = {}
    pipes, balances, loops = [], [], []
    for key, e in edges.items():
        q = flows[key]
        exact_q = rational(q)
        h = loss(e["exact_r"], exact_q)
        signed_drops[key] = h
        a, b = e["from"], e["to"]
        incoming[a] -= exact_q
        incoming[b] += exact_q
        pipes.append({"id": key, "from": a, "to": b, "flow_L_s": q,
                      "loss_m": float(h), "law_error_m": float(exact_heads[a] - exact_heads[b] - h)})
    for v, n in nodes.items():
        net = incoming[v]
        balances.append({"id": v, "head_m": heads[v], "net_in_L_s": float(net),
                         "demand_L_s": n.get("demand"),
                         "mass_error_L_s": float(net - n["exact_demand"]) if "demand" in n else None,
                         "reservoir_supply_L_s": float(-net) if "head" in n else None,
                         "fixed_head_error_m": float(exact_heads[v] - n["exact_head"]) if "head" in n else None})
    for path in cycles:
        steps = [{"edge": k, "sign": s, "drop_m": float(s * signed_drops[k])} for k, s in path]
        loops.append({"steps": steps, "closure_m": float(sum(s*signed_drops[k] for k,s in path))})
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
        # A difference between two representable demands may underflow on export.
        with localcontext() as ctx:
            ctx.prec = len(str(abs(net_demand.numerator))) + len(str(net_demand.denominator)) + 1
            exact = Decimal(net_demand.numerator) / Decimal(net_demand.denominator)
        return dict(info, status="infeasible", reason="无定水头源且子网总需求非零",
                    total_demand_exact_L_s=str(exact))
    parent = tree(adjacency(nodes, edges), root)
    flows = dict.fromkeys(edges, 0.)
    for v, node in nodes.items():
        for k, s in route(parent, root, v):
            flows[k] += s * node.get("demand", 0)
    cycles = basis(parent, edges)
    equations = [(p, 0.) for p in cycles]
    root_head = nodes[root].get("head", 0.)
    equations.extend((route(parent, root, v), float(nodes[root]["exact_head"] - nodes[v]["exact_head"]))
                     for v in anchors[1:])

    # Rescale tiny flows before squaring; the scale cancels from the equations.
    inferred = [math.sqrt(abs(h)) / math.sqrt(max(edges[k]["r"] for k,_ in p)) for p,h in equations]
    typical = max([abs(q) for q in flows.values()] + inferred + [0.])
    scale = typical if 0 < typical < 1e-12 else 1.
    flows = {k:q / scale for k,q in flows.items()}
    equations = [(p, h / scale / scale) for p,h in equations]

    def balanced(path, target):
        terms = [s * loss(edges[k]["r"], flows[k]) for k,s in path]
        magnitude = abs(target) + math.fsum(abs(x) for x in terms)
        threshold = min(HEAD_TOL / scale / scale / 16, magnitude * 1e-10)
        return abs(math.fsum(terms) - target) <= threshold

    for iteration in range(MAX_SWEEPS + 1):
        if iteration == MAX_SWEEPS or all(balanced(p,h) for p,h in equations):
            break
        for path, target in equations:
            sweep(flows, edges, path, target)
    converged = all(balanced(p,h) for p,h in equations)
    flows = {k:q * scale for k,q in flows.items()}
    heads = {root: root_head}
    for v, step in parent.items():
        if step:
            a, k, s = step
            heads[v] = heads[a] - s * loss(edges[k]["r"], flows[k])
    report = audit(nodes, edges, heads, flows, cycles)
    status = "solved" if anchors else "relative"
    if not converged or not report["passed"]:
        status = "unconverged"
    return dict(info, status=status, sweeps=iteration, iteration_converged=converged, reference=root,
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
