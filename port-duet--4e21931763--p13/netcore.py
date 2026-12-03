"""An interaction net has one wire endpoint per port and explicit nullary wires."""
from collections import defaultdict, deque
import hashlib
import json
import re


class NetError(ValueError):
    pass


def insist(value, message):
    if not value:
        raise NetError(message)


def identifier(name):
    return isinstance(name, str) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name)


def fields(obj, required, optional=()):
    insist(isinstance(obj, dict), "expected JSON object")
    missing = set(required).difference(obj)
    extra = set(obj).difference(required, optional)
    insist(not missing, f"missing fields: {sorted(missing)}")
    insist(not extra, f"unknown fields: {sorted(extra)}")


def integer(value, what):
    insist(type(value) is int and value >= 0, f"{what} must be a nonnegative integer")
    return value


def normal_wires(wires):
    return sorted(sorted(edge) for edge in wires)


def normal_net(raw, symbols):
    fields(raw, ("nodes", "wires", "free"), ("loops",))
    nodes, free, wires = (raw[k] for k in ("nodes", "free", "wires"))
    insist(isinstance(nodes, dict), "nodes must map instance ids to symbols")
    insist(isinstance(free, list) and all(identifier(p) for p in free), "invalid free port list")
    insist(len(set(free)) == len(free), "duplicate free port")
    ports = {"@" + name for name in free}
    for name, kind in nodes.items():
        insist(identifier(name), f"invalid node id: {name!r}")
        insist(isinstance(kind, str) and kind in symbols, f"{name}: unknown symbol {kind!r}")
        ports.update(f"{name}.{i}" for i in range(symbols[kind] + 1))
    insist(isinstance(wires, list), "wires must be a list")
    seen = set()
    for i, wire in enumerate(wires):
        insist(isinstance(wire, list) and len(wire) == 2, f"wire {i}: expected two ports")
        for p in wire:
            insist(isinstance(p, str) and p in ports, f"wire {i}: unknown port {p!r}")
            insist(p not in seen, f"wire {i}: repeated port {p}")
            seen.add(p)
    insist(seen == ports, f"unwired ports: {sorted(ports - seen)}")
    return dict(nodes=dict(sorted(nodes.items())), free=sorted(free), wires=normal_wires(wires),
                loops=integer(raw.get("loops", 0), "loops"))


def mate_map(net):
    return {p: q for wire in net["wires"] for p, q in (wire, reversed(wire))}


def owner(port):
    return port.split(".", 1)[0]


def component_count(net):
    vertices = set(net["nodes"]) | {"@" + name for name in net["free"]}
    neighbors = defaultdict(set)
    for a, b in net["wires"]:
        x, y = owner(a), owner(b)
        neighbors[x].add(y)
        neighbors[y].add(x)
    count = net["loops"]
    while vertices:
        count += 1
        stack = [vertices.pop()]
        while stack:
            for neighbor in neighbors[stack.pop()]:
                if neighbor in vertices:
                    vertices.remove(neighbor)
                    stack.append(neighbor)
    return count


def component_codes(net, symbols):
    """Canonical colored, port-ordered graph. Boundary labels are fixed pointwise."""
    mate = mate_map(net)
    cells = net["nodes"]
    remaining = set(cells) | {"@" + b for b in net["free"]}

    def walk(root):
        numbers = {root: 0}
        queue = deque([root])
        records = []
        while queue:
            vertex = queue.popleft()
            boundary = vertex.startswith("@")
            label = vertex if boundary else cells[vertex]
            ports = [vertex] if boundary else [f"{vertex}.{i}" for i in range(symbols[label] + 1)]
            targets = []
            for port in ports:
                target = mate[port]
                neighbor = owner(target)
                if neighbor not in numbers:
                    numbers[neighbor] = len(numbers)
                    queue.append(neighbor)
                slot = -1 if target.startswith("@") else int(target.split(".")[1])
                targets.append((numbers[neighbor], slot))
            records.append((label, tuple(targets)))
        return tuple(records), numbers.keys()

    codes = []
    while remaining:
        code, component = walk(min(remaining))
        boundaries = [v for v in component if v.startswith("@")]
        if boundaries:
            code = walk(min(boundaries))[0]
        else:
            code = min(walk(v)[0] for v in component)
        remaining.difference_update(component)
        codes.append(code)
    return tuple(sorted(codes)), net["loops"]


def rulebook(raw):
    fields(raw, ("symbols", "rules"))
    symbols = raw["symbols"]
    insist(isinstance(symbols, dict), "symbols must map names to arities")
    for name, arity in symbols.items():
        insist(identifier(name), f"invalid symbol name {name!r}")
        integer(arity, f"arity of {name}")
    table = {}
    insist(isinstance(raw["rules"], list), "rules must be a list")
    for i, rule in enumerate(raw["rules"]):
        fields(rule, ("lhs", "nodes", "wires"), ("loops",))
        lhs = rule["lhs"]
        insist(isinstance(lhs, list) and len(lhs) == 2 and
               all(isinstance(x, str) and x in symbols for x in lhs), f"rule {i}: invalid lhs")
        key = tuple(sorted(lhs))
        insist(key not in table, f"duplicate unordered rule {key}")
        free = [side + str(j) for side, kind in zip("LR", lhs)
                for j in range(1, symbols[kind] + 1)]
        try:
            rhs = normal_net(dict(nodes=rule["nodes"], wires=rule["wires"],
                                  loops=rule.get("loops", 0), free=free), symbols)
        except NetError as error:
            raise NetError(f"rule {i} {lhs}: {error}") from error
        if lhs[0] == lhs[1]:
            def flip(p):
                if p.startswith("@"):
                    return "@" + ("R" if p[1] == "L" else "L") + p[2:]
                return p
            swapped = dict(rhs, wires=[[flip(p), flip(q)] for p, q in rhs["wires"]])
            insist(component_codes(rhs, symbols) == component_codes(swapped, symbols),
                   f"rule {i}: equal-symbol interaction must be symmetric under side exchange")
        table[key] = (tuple(lhs), rhs)
    return symbols, table


def pairs(net, table):
    active, blocked = [], []
    for p, q in net["wires"]:
        if p.endswith(".0") and q.endswith(".0"):
            a, b = sorted((owner(p), owner(q)))
            key = tuple(sorted((net["nodes"][a], net["nodes"][b])))
            (active if key in table else blocked).append((a, b))
    return sorted(active), sorted(blocked)


def glue(segments):
    """Degree-two seam vertices disappear. Preserve parallel edges in a 2-cycle."""
    neighbors = defaultdict(list)
    for p, q in segments:
        neighbors[p].append(q)
        neighbors[q].append(p)
    pending = set(neighbors)
    edges, loops = [], 0
    while pending:
        root = pending.pop()
        stack = [root]
        terminals = []
        while stack:
            p = stack.pop()
            if not p.startswith("$"):
                terminals.append(p)
            for q in neighbors[p]:
                if q in pending:
                    pending.remove(q)
                    stack.append(q)
        if terminals:
            insist(len(terminals) == 2, "invalid local seam")
            edges.append(terminals)
        else:
            loops += 1
    return normal_wires(edges), loops


def fresh_ids(nodes, local_nodes, tick):
    # Deterministic, globally fresh within this transition, including retiring nodes.
    names = {}
    for local in local_nodes:
        fresh = f"_r{tick}_{local}"
        while fresh in nodes or fresh in names.values():
            fresh += "_"
        names[local] = fresh

    return names


def reduce_pair(net, symbols, table, pair, tick):
    a, b = pair
    nodes = net["nodes"]
    key = tuple(sorted((nodes[a], nodes[b])))
    lhs, rhs = table[key]
    if nodes[a] != lhs[0]:
        a, b = b, a
    seam = {f"{node}.{j}": f"${side}{j}" for side, node in zip("LR", (a, b))
            for j in range(1, symbols[nodes[node]] + 1)}
    principal = {a + ".0", b + ".0"}
    retained, segments = [], []
    for wire in net["wires"]:
        p, q = wire
        if {p, q} == principal:
            continue
        if p in seam or q in seam:
            segments.append((seam.get(p, p), seam.get(q, q)))
        else:
            retained.append(wire)
    names = fresh_ids(nodes, rhs["nodes"], tick)

    def attach(p):
        if p.startswith("@"):
            return "$" + p[1:]
        local, slot = p.split(".")
        return names[local] + "." + slot

    segments.extend((attach(p), attach(q)) for p, q in rhs["wires"])
    edges, loops = glue(segments)
    new_nodes = {n: k for n, k in nodes.items() if n not in (a, b)}
    new_nodes.update({names[n]: k for n, k in rhs["nodes"].items()})
    new = normal_net(dict(nodes=new_nodes, free=net["free"], wires=retained + edges,
                          loops=net["loops"] + loops + rhs["loops"]), symbols)
    return new


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(data.encode()).hexdigest()


def read_output(net, symbols):
    mates = mate_map(net)
    outputs = {}
    for b in net["free"]:
        p = mates["@" + b]
        count = 0
        seen = set()
        while p.endswith(".0") and p not in seen:
            seen.add(p)
            cell = owner(p)
            kind = net["nodes"][cell]
            if kind == "Z" and symbols[kind] == 0:
                outputs[b] = count
                break
            if kind != "S" or symbols[kind] != 1:
                break
            count += 1
            p = mates[cell + ".1"]
        if b not in outputs:
            outputs[b] = {"successor_prefix": count, "at": p}
    return outputs
