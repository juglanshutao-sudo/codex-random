"""Eliminate SSA phi nodes using edge-local parallel copies."""
from compiler import verify
from ir import check_format, graph


def mutable_name(value):
    # SSA names have one dot and a numeric suffix. Splitting at the final "__"
    # recovers the original name unambiguously even when it contains underscores.
    return value.replace(".", "__") if isinstance(value, str) else value


def allocate(base, taken):
    candidate = base
    suffix = 0
    while candidate in taken:
        suffix += 1
        candidate = f"{base}_{suffix}"
    taken.add(candidate)
    return candidate


def schedule(copies, taken):
    """Serialize simultaneous assignments, saving an old value when a cycle remains."""
    waiting = {dest: src for dest, src in copies.items() if dest != src}
    code = []
    while waiting:
        sources = set(waiting.values())
        ready = next((dest for dest in sorted(waiting) if dest not in sources), None)
        if ready is not None:
            code.append([ready, "mov", waiting.pop(ready)])
            continue
        # All remaining destinations are read somewhere; preserve one old value
        # before any dependent read so its destination becomes ready.
        saved = min(waiting)
        temp = allocate("__phi_tmp", taken)
        code.append([temp, "mov", saved])
        waiting = {dest: temp if src == saved else src for dest, src in waiting.items()}
    return code


def lower(p):
    verify(p)
    successors, predecessors = graph(p)
    blocks, taken_vars = {}, set()
    params = [mutable_name(v) for v in p["params"]]
    taken_vars.update(params)
    for label, block in p["blocks"].items():
        code = []
        taken_vars.update(mutable_name(dest) for dest in block["phi"])
        for dest, op, *args in block["code"]:
            mapped = mutable_name(dest)
            taken_vars.add(mapped)
            code.append([mapped, op, *map(mutable_name, args)])
        term = block["term"].copy()
        if term[0] in ("ret", "br"):
            term[1] = mutable_name(term[1])
        blocks[label] = {"code": code, "term": term}

    labels = set(blocks)
    plan = []
    for target, block in p["blocks"].items():
        if not block["phi"]:
            continue
        for source in sorted(predecessors[target]):
            copies = {mutable_name(dest): mutable_name(incoming[source]) for dest, incoming in block["phi"].items()}
            moves = schedule(copies, taken_vars)
            if not moves:
                continue
            if len(successors[source]) == 1:
                location, placement = source, "predecessor_end"
                blocks[source]["code"].extend(moves)
            elif len(predecessors[target]) == 1:
                location, placement = target, "successor_start"
                blocks[target]["code"][:0] = moves
            else:
                location = allocate(f"edge_{source}_to_{target}", labels)
                placement = "split_edge"
                blocks[location] = {"code": moves.copy(), "term": ["jmp", target]}
                term = blocks[source]["term"]
                # Only the two destinations are labels; the branch condition is a value.
                for index in (2, 3):
                    if term[index] == target:
                        term[index] = location
            plan.append({"edge": [source, target], "placement": placement, "block": location,
                         "parallel": copies, "scheduled": moves})
    result = {"kind": "mutable", "params": params, "entry": p["entry"], "blocks": blocks}
    check_format(result)
    graph(result)
    return result, plan
