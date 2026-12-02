"""CFG format, JSON diagnostics, and iterative control-flow analyses."""
import json
import re
from pathlib import Path


class Diagnostic(ValueError):
    pass


OPS = {"mov": 1, "add": 2, "sub": 2, "mul": 2, "lt": 2, "eq": 2}
IDENT = r"[A-Za-z_][A-Za-z_0-9]*"


def require(ok, message):
    if not ok:
        raise Diagnostic(message)


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def names(value, ssa=False):
    pattern = IDENT + (r"\.[0-9]+" if ssa else "")
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def check_format(p, ssa=False):
    kind = "ssa" if ssa else "mutable"
    require(isinstance(p, dict) and set(p) == {"kind", "params", "entry", "blocks"},
            "program requires exactly kind, params, entry and blocks")
    require(p["kind"] == kind, f"expected {kind} program")
    params, blocks, entry = p["params"], p["blocks"], p["entry"]
    require(isinstance(params, list) and all(names(n, ssa) for n in params), "invalid parameter list")
    require(len(set(params)) == len(params), "duplicate parameter")
    require(isinstance(blocks, dict) and blocks and all(names(n) for n in blocks), "invalid blocks")
    require(names(entry) and entry in blocks, "entry block missing")

    def operand(v):
        return type(v) is int or names(v, ssa)

    for label, block in blocks.items():
        keys = {"code", "term", "phi"} if ssa else {"code", "term"}
        require(isinstance(block, dict) and set(block) == keys, f"{label}: expected fields {sorted(keys)}")
        require(isinstance(block["code"], list), f"{label}: code must be a list")
        for index, ins in enumerate(block["code"]):
            where = f"{label}.code[{index}]"
            require(isinstance(ins, list) and len(ins) >= 2 and names(ins[0], ssa), f"{where}: bad assignment")
            op = ins[1]
            require(isinstance(op, str) and op in OPS, f"{where}: unknown opcode {op}")
            require(len(ins) == 2 + OPS[op] and all(map(operand, ins[2:])), f"{where}: bad operands for {op}")
        t = block["term"]
        require(isinstance(t, list) and t and isinstance(t[0], str), f"{label}: invalid terminator")
        arity = {"jmp": 1, "br": 3, "ret": 1}.get(t[0])
        require(arity == len(t) - 1, f"{label}: bad terminator {t[0]}")
        if t[0] in ("br", "ret"):
            require(operand(t[1]), f"{label}: invalid terminator operand")
        for target in successors(t):
            require(names(target) and target in blocks, f"{label}: unknown target {target}")
        if ssa:
            require(isinstance(block["phi"], dict), f"{label}: phi must be a map")
            for dest, incoming in block["phi"].items():
                require(names(dest, True) and isinstance(incoming, dict), f"{label}: malformed phi")
                require(all(names(src) and operand(v) for src, v in incoming.items()), f"{label}: malformed incoming")


def successors(term):
    if term[0] == "jmp":
        return term[1:]
    if term[0] == "br":
        return term[2:]
    return []


def graph(p):
    blocks, entry = p["blocks"], p["entry"]
    succ = {b: set(successors(block["term"])) for b, block in blocks.items()}
    pred = {b: set() for b in blocks}
    for b, targets in succ.items():
        for target in targets:
            pred[target].add(b)
    require(not pred[entry], f"{entry}: entry has predecessors; add a fresh entry block")
    seen, pending = set(), [entry]
    while pending:
        b = pending.pop()
        if b not in seen:
            seen.add(b)
            pending.extend(succ[b] - seen)
    missing = sorted(set(blocks) - seen)
    require(not missing, f"unreachable blocks: {', '.join(missing)}")
    return succ, pred


def dominance(p):
    succ, pred = graph(p)
    entry, blocks = p["entry"], set(p["blocks"])
    dom = {b: ({entry} if b == entry else set(blocks)) for b in blocks}
    changed = True
    while changed:
        changed = False
        for b in sorted(blocks - {entry}):
            result = {b} | set.intersection(*(dom[parent] for parent in pred[b]))
            if dom[b] != result:
                dom[b] = result
                changed = True
    idom = {entry: None}
    for b in blocks - {entry}:
        idom[b] = max(dom[b] - {b}, key=lambda ancestor: len(dom[ancestor]))
    frontier = {b: set() for b in blocks}
    for target, predecessors in pred.items():
        if len(predecessors) < 2:
            continue
        for runner in predecessors:
            while runner != idom[target]:
                frontier[runner].add(target)
                runner = idom[runner]
    return succ, pred, dom, idom, frontier


def cycle_regions(p):
    """Maximal cyclic SCCs, with external entry edges and entry targets."""
    check_format(p)
    succ, pred = graph(p)
    seen, postorder = set(), []
    pending = [(p["entry"], False)]
    while pending:
        block, exiting = pending.pop()
        if exiting:
            postorder.append(block)
        elif block not in seen:
            seen.add(block)
            pending.append((block, True))
            pending.extend((s, False) for s in sorted(succ[block], reverse=True))

    assigned, regions = set(), []
    for root in reversed(postorder):
        if root in assigned:
            continue
        region, todo = set(), [root]
        assigned.add(root)
        while todo:
            b = todo.pop()
            region.add(b)
            for source in pred[b] - assigned:
                assigned.add(source)
                todo.append(source)
        if len(region) == 1 and root not in succ[root]:
            continue
        edges = sorted([src, dst] for dst in region for src in pred[dst] - region)
        headers = sorted({dst for _, dst in edges})
        regions.append({"blocks": sorted(region), "entry_edges": edges, "headers": headers,
                        "multiple_entry": len(headers) > 1})
    return sorted(regions, key=lambda item: item["blocks"])
