"""Pruned SSA via iterated dominance frontiers and dominator-tree renaming."""
from collections import defaultdict, deque

from ir import check_format, dominance, require


def live_inputs(p, succ):
    local_defs, exposed = {}, {}
    for b, block in p["blocks"].items():
        defs, uses = set(), set()
        for dest, _, *args in block["code"]:
            uses.update(a for a in args if isinstance(a, str) and a not in defs)
            defs.add(dest)
        term = block["term"]
        if term[0] in ("br", "ret") and isinstance(term[1], str) and term[1] not in defs:
            uses.add(term[1])
        local_defs[b], exposed[b] = defs, uses
    live = {b: set() for b in succ}
    changed = True
    while changed:
        changed = False
        for b in reversed(list(succ)):
            after = set().union(*(live[target] for target in succ[b]))
            before = exposed[b] | (after - local_defs[b])
            if before != live[b]:
                live[b] = before
                changed = True
    return live, local_defs


def build(p):
    check_format(p)
    succ, _, _, idom, frontier = dominance(p)
    entry, blocks = p["entry"], p["blocks"]
    live, defs = live_inputs(p, succ)
    sites = defaultdict(set)
    for name in p["params"]:
        sites[name].add(entry)
    for b in blocks:
        for name in defs[b]:
            sites[name].add(b)
    placed = {b: {} for b in blocks}
    for name, sources in sorted(sites.items()):
        todo = list(sources)
        while todo:
            for join in frontier[todo.pop()]:
                if name in live[join] and name not in placed[join]:
                    placed[join][name] = {}
                    if join not in sources:
                        todo.append(join)

    tree = {b: [] for b in blocks}
    for child, father in idom.items():
        if father is not None:
            tree[father].append(child)
    serial, stacks = defaultdict(int), defaultdict(list)

    def define(name):
        version = f"{name}.{serial[name]}"
        serial[name] += 1
        stacks[name].append(version)
        return version

    def read(value, where):
        if isinstance(value, str):
            require(stacks[value], f"{where}: {value} may be uninitialized")
            return stacks[value][-1]
        return value

    out = {b: {"phi": {}, "code": [], "term": []} for b in blocks}
    result = {"kind": "ssa", "params": [define(n) for n in p["params"]], "entry": entry, "blocks": out}
    visits = [(entry, None)]
    while visits:
        b, exiting = visits.pop()
        if exiting is not None:
            for name in reversed(exiting):
                stacks[name].pop()
            continue
        introduced = []
        for name, incoming in sorted(placed[b].items()):
            out[b]["phi"][define(name)] = incoming
            introduced.append(name)
        for index, (dest, op, *args) in enumerate(blocks[b]["code"]):
            uses = [read(arg, f"{b}.code[{index}]") for arg in args]
            out[b]["code"].append([define(dest), op, *uses])
            introduced.append(dest)
        term = list(blocks[b]["term"])
        if term[0] in ("br", "ret"):
            term[1] = read(term[1], f"{b}.term")
        out[b]["term"] = term
        for target in sorted(succ[b]):
            for name, incoming in placed[target].items():
                incoming[b] = read(name, f"edge {b} -> {target}")
        visits.append((b, introduced))
        visits.extend((child, None) for child in sorted(tree[b], reverse=True))
    verify(result)
    return result


def verify(p):
    check_format(p, ssa=True)
    succ, pred, dom, _, _ = dominance(p)
    defs = {}

    def define(value, b, pos):
        require(value not in defs, f"{b}: duplicate definition of {value}")
        defs[value] = (b, pos)

    for param in p["params"]:
        define(param, p["entry"], -2)
    for b, block in p["blocks"].items():
        for dest, incoming in block["phi"].items():
            missing, extra = sorted(pred[b] - incoming.keys()), sorted(incoming.keys() - pred[b])
            require(pred[b] and not (missing or extra),
                    f"{b}: {dest} predecessors must be {sorted(pred[b])}; missing={missing}, extra={extra}")
            define(dest, b, -1)
        for pos, ins in enumerate(block["code"]):
            define(ins[0], b, pos)

    def use(value, b, pos, context):
        if type(value) is int:
            return
        require(value in defs, f"{context}: undefined {value}")
        site, origin = defs[value]
        if site in dom[b] and (site != b or origin < pos):
            return
        definition = f"{site}.code[{origin}]" if origin >= 0 else f"{site} phi/parameter"
        if site == b:
            detail = "move the definition before its use"
        else:
            # A failed dominance check guarantees a path avoiding the definition.
            parent = {p["entry"]: None}
            todo = deque(parent)
            while b not in parent:
                current = todo.popleft()
                for target in sorted(succ[current] - {site} - parent.keys()):
                    parent[target] = current
                    todo.append(target)
            bypass, current = [], b
            while current is not None:
                bypass.append(current)
                current = parent[current]
            detail = "path avoiding definition: " + " -> ".join(reversed(bypass))
        require(False, f"{context}: {value} does not dominate this use; defined at {definition}; {detail}")

    for b, block in p["blocks"].items():
        for dest, incoming in block["phi"].items():
            for source, value in incoming.items():
                use(value, source, len(p["blocks"][source]["code"]), f"edge {source} -> {b} ({dest})")
        for pos, (_, _, *args) in enumerate(block["code"]):
            for arg in args:
                use(arg, b, pos, f"{b}.code[{pos}]")
        if block["term"][0] in ("br", "ret"):
            use(block["term"][1], b, len(block["code"]), f"{b}.term")
    return {"verified": True, "blocks": len(p["blocks"]), "definitions": len(defs),
            "phis": sum(len(block["phi"]) for block in p["blocks"].values())}


def analyze(p):
    check_format(p)
    succ, pred, dom, idom, frontier = dominance(p)
    live, _ = live_inputs(p, succ)
    return {b: {"predecessors": sorted(pred[b]), "dominators": sorted(dom[b]), "idom": idom[b],
                "frontier": sorted(frontier[b]), "live_in": sorted(live[b])} for b in p["blocks"]}
