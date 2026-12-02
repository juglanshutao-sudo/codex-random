"""Independent proof checker. Imports neither the allocator nor the lowering pass."""
from collections import defaultdict
from itertools import combinations
import re


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check(blocks, report, budget):
    require(type(budget) is int and budget > 0, "invalid budget")
    require(isinstance(report, dict), "certificate must be an object")
    for name in ("registers", "peak_live", "spill_slots"):
        require(type(report.get(name)) is int, f"{name} must be an integer")
    require(report["registers"] == budget, "wrong budget")
    points = {(b, j): inst for b, code in blocks.items() for j, inst in enumerate(code)}
    preds = defaultdict(list)
    succ = {}
    for (b, j), inst in points.items():
        nexts = ([(s, 0) for s in inst.targets] if j == len(blocks[b])-1 else [(b, j+1)])
        succ[b, j] = nexts
        for s in nexts:
            preds[s].append((b, j))

    # For each use trace permitted predecessors until the first intervening definition.
    # Unlike the allocator, this does not construct or iterate block transfer equations.
    before = {p: set() for p in points}
    seeds = defaultdict(list)
    names = set()
    for p, inst in points.items():
        if inst.dest:
            names.add(inst.dest)
        for v in inst.uses:
            names.add(v)
            seeds[v].append(p)
    for v, pending in seeds.items():
        while pending:
            p = pending.pop()
            if v in before[p]:
                continue
            before[p].add(v)
            pending.extend(q for q in preds[p] if points[q].dest != v)
    require(not before[next(iter(points))], "an entry path reads an uninitialized value")
    homes = report["homes"]
    require(set(homes) == names, "homes must cover all variables exactly")
    slots = set()
    for v, home in homes.items():
        require(isinstance(home, str) and re.fullmatch(r"[rs](0|[1-9][0-9]*)", home),
                f"invalid home for {v}")
        if home.startswith("r"):
            require(int(home[1:]) < budget, f"{v} exceeds register budget")
        else:
            require(home not in slots, "stack slot assigned twice")
            slots.add(home)
    require(slots == {f"s{i}" for i in range(len(slots))} and len(slots) == report["spill_slots"],
            "inconsistent spill slot count")
    expected_edges = set()
    witnesses = {}
    peak = 0
    require(set(report["blocks"]) == set(blocks) == set(report["machine"]), "block set mismatch")
    for b, code in blocks.items():
        view = report["blocks"][b]
        require(len(view["instructions"]) == len(code) == len(report["machine"][b]), f"{b}: row count")
        require(view["successors"] == list(code[-1].targets), f"{b}: successors")
        require(view["in"] == sorted(before[b, 0]), f"{b}: entry liveness")
        block_def, block_use = set(), set()
        for j, inst in enumerate(code):
            point = b, j
            live = before[point]
            after = set().union(*(before[q] for q in succ[point]))
            block_use.update(v for v in inst.uses if v not in block_def)
            if inst.dest:
                block_def.add(inst.dest)
            label = f"{b}, line {inst.line}"
            row = view["instructions"][j]
            require(type(row["line"]) is int and row["line"] == inst.line and
                    row["instruction"] == inst.text, label + ": source")
            require(row["before"] == sorted(live) and row["after"] == sorted(after),
                    label + ": instruction liveness")
            peak = max(peak, len(live), len(after))
            writes = after | ({inst.dest} if inst.dest else set())
            witnesses[inst.line] = {"live before": live, "live after or written": writes}
            for group in [live, writes]:
                expected_edges.update(combinations(sorted(group), 2))
                require(len({homes[v] for v in group}) == len(group), label + ": homes conflict")
            check_group(inst, live, after, homes, report["machine"][b][j], label)
        require(view["out"] == sorted(after), f"{b}: exit liveness")
        require(view["use"] == sorted(block_use) and view["def"] == sorted(block_def), f"{b}: use/def")
    require(report["peak_live"] == peak, "peak pressure mismatch")
    recorded = [tuple(edge["pair"]) for edge in report["edges"]]
    require(set(recorded) == expected_edges and len(recorded) == len(expected_edges),
            "interference edge mismatch")
    for edge in report["edges"]:
        # Verify that the source line really witnesses this edge.
        require(edge["reason"] in {"live before", "live after or written"}, "invalid edge reason")
        require(type(edge["line"]) is int, "witness line must be an integer")
        where = witnesses.get(edge["line"], {}).get(edge["reason"], set())
        require(set(edge["pair"]) <= where, "invalid interference witness")
    return len(points)


def check_group(inst, before, after, homes, group, label):
    """Give live-in variables distinct symbols, interpret one bundle and check all live exits."""
    values = {homes[v]: ("in", v) for v in before}
    expected_inputs = tuple(("in", v) for v in inst.uses)
    op = inst.op
    expected = ((op, *inst.args) if op in {"const", "arg"} else (op, *expected_inputs))
    if op == "copy":
        expected = expected_inputs[0]
    registers = {h for h in homes.values() if h.startswith("r")} | {"t0", "t1"}
    slots = {h for h in homes.values() if h.startswith("s")}
    seen_main = False
    for i, line in enumerate(group):
        require(type(line) is list and len(line) >= 2, label + ": malformed machine op")
        name, dest, *args = line
        if name == "load":
            require(len(args) == 1 and args[0] in slots and dest in registers, label + ": load")
            values[dest] = values[args[0]]
        elif name == "store":
            require(len(args) == 1 and args[0] in registers and dest in slots, label + ": store")
            values[dest] = values[args[0]]
        else:
            require(not seen_main and name == op, label + ": wrong main opcode")
            seen_main = True
            if inst.dest:
                require(dest in registers, label + ": invalid destination")
                if op in {"arg", "const"}:
                    require(tuple(args) == inst.args, label + ": changed immediate")
                    values[dest] = (op, *args)
                else:
                    require(all(r in registers for r in args), label + ": memory operand")
                    arguments = tuple(values[r] for r in args)
                    require(arguments == expected_inputs, label + ": wrong operands")
                    values[dest] = arguments[0] if op == "copy" else (op, *arguments)
            else:
                full = [dest, *args]
                n = len(inst.uses)
                require(i == len(group)-1 and tuple(full[n:]) == inst.targets, label + ": branch target")
                require(all(r in registers for r in full[:n]) and
                        tuple(values[r] for r in full[:n]) == expected_inputs, label + ": terminator operand")
    require(seen_main, label + ": missing main opcode")
    if inst.dest:
        require(values.get(homes[inst.dest]) == expected, label + ": result lost")
    for v in after - {inst.dest}:
        require(values.get(homes[v]) == ("in", v), label + ": live value clobbered")
