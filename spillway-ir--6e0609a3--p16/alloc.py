"""Whole-interval linear scan, stack-slot coloring and lowering."""
import heapq


def ranges(block):
    intervals = {}
    for index, stmt in enumerate(block):
        for value in stmt.uses():
            intervals[value][1] = 2 * index + 1
        if stmt.name:
            intervals[stmt.name] = [2 * index + 1, 2 * index + 2]
    return intervals


def allocate(block, registers):
    if type(registers) is not int or not 2 <= registers <= 32:
        raise ValueError("register budget must be between 2 and 32 inclusive")
    spans = ranges(block)
    active = {}
    homes = {}
    for name, (start, end) in spans.items():
        active = {reg: val for reg, val in active.items() if spans[val][1] > start}
        free = next((r for r in range(registers - 2) if r not in active), None)
        if free is None and active:
            victim = max(active, key=lambda reg: (spans[active[reg]][1], reg))
            if spans[active[victim]][1] > end:
                homes[active[victim]] = None
                free = victim
        if free is None:
            homes[name] = None
        else:
            active[free] = name
            homes[name] = ["reg", free]
    # Eviction assigns the old value's entire interval to memory. Lower only
    # after this decision, so no unmodeled mid-interval move is needed.
    busy, available = [], []
    slots = 0
    for name, (start, end) in spans.items():
        if homes[name] is not None:
            continue
        while busy and busy[0][0] <= start:
            _, release = heapq.heappop(busy)
            heapq.heappush(available, release)
        if available:
            slot = heapq.heappop(available)
        else:
            slot = slots
            slots += 1
        homes[name] = ["slot", slot]
        heapq.heappush(busy, (end, slot))
    return spans, homes, slots


def build(source, registers):
    from ir import parse
    block = parse(source)
    spans, homes, slots = allocate(block, registers)
    lengths, code = [], []
    for stmt in block:
        begin = len(code)
        materialized = {}
        operands = []
        for name in stmt.uses():
            kind, number = homes[name]
            if kind == "slot":
                if name not in materialized:
                    scratch = registers - 2 + len(materialized)
                    code.append(["LD", scratch, number])
                    materialized[name] = scratch
                number = materialized[name]
            operands.append(number)
        if stmt.op == "ret":
            code.append(["RET", stmt.bits, operands[0]])
        else:
            kind, home = homes[stmt.name]
            dest = home if kind == "reg" else registers - 2
            if stmt.op in ("const", "arg"):
                code.append(["IMM" if stmt.op == "const" else "ARG",
                             stmt.bits, dest, stmt.args[0]])
            else:
                code.append([stmt.op.upper(), stmt.bits, dest, *operands])
            if kind == "slot":
                code.append(["ST", home, dest])
        lengths.append(len(code) - begin)
    homes_table = {name: [*spans[name], *homes[name]] for name in spans}
    return {"format": "spillway/1", "source": source, "homes": homes_table,
            "groups": lengths, "target": {"registers": registers, "slots": slots, "code": code}}
