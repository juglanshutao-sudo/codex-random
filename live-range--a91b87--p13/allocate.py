"""Block fixed point, instruction interference and optimistic graph coloring."""
from fractions import Fraction
from itertools import combinations


def analyze(blocks, k, spill_costs=None):
    if type(k) is not int or k < 1:
        raise ValueError("register budget must be positive")
    use, defs = {}, {}
    names = set()
    for b, code in blocks.items():
        use[b], defs[b] = set(), set()
        for inst in code:
            use[b].update(set(inst.uses) - defs[b])
            if inst.dest:
                defs[b].add(inst.dest)
        names.update(use[b] | defs[b])

    entry = {b: set() for b in blocks}
    exit_ = {b: set() for b in blocks}
    history = []
    while True:
        changed = []
        for b in reversed(blocks):
            out = set().union(*(entry[s] for s in blocks[b][-1].targets))
            before = use[b] | (out - defs[b])
            if out != exit_[b] or before != entry[b]:
                changed.append(b)
            entry[b], exit_[b] = before, out
        history.append(changed)
        if not changed:
            break
    unbound = entry[next(iter(blocks))]
    if unbound:
        raise ValueError("read before definition on an entry path: " + ", ".join(sorted(unbound)))

    neighbors = {v: set() for v in names}
    blocks_report = {}
    edge_reason = {}
    peak = 0

    def link(group, line, reason):
        for a, b in combinations(sorted(group), 2):
            neighbors[a].add(b)
            neighbors[b].add(a)
            edge_reason.setdefault((a, b), (line, reason))

    for b, code in blocks.items():
        after = exit_[b]
        rows = []
        for inst in reversed(code):
            before = (after - {inst.dest}) | set(inst.uses)
            link(before, inst.line, "live before")
            # A dead write still clobbers the physical register chosen for it.
            writes = after | {inst.dest} if inst.dest else after
            link(writes, inst.line, "live after or written")
            rows.append({"line": inst.line, "instruction": inst.text, "before": sorted(before),
                         "after": sorted(after)})
            peak = max(peak, len(before), len(after))
            after = before
        blocks_report[b] = {"successors": list(code[-1].targets), "use": sorted(use[b]),
                            "def": sorted(defs[b]), "in": sorted(entry[b]), "out": sorted(exit_[b]),
                            "instructions": list(reversed(rows))}

    pending = set(neighbors)
    stack = []
    while pending:
        degree = {v: len(neighbors[v] & pending) for v in pending}
        easy = [v for v in pending if degree[v] < k]
        if easy:
            v = min(easy, key=lambda a: (degree[a], a))
        elif spill_costs is None:
            v = min(pending, key=lambda a: (-degree[a], a))
        else:
            # Price one freed interference neighbour in sampled stack accesses.
            v = min(pending, key=lambda a: (Fraction(spill_costs[a], degree[a]), -degree[a], a))
        stack.append({"variable": v, "degree": degree[v], "optimistic": not bool(easy)})
        pending.remove(v)
    homes = {}
    slots = 0
    for step in reversed(stack):
        v = step["variable"]
        taken = {homes[n] for n in neighbors[v] if n in homes}
        for i in range(k):
            home = f"r{i}"
            if home not in taken:
                break
        else:
            home = f"s{slots}"
            slots += 1
        homes[v] = home
    return {"registers": k, "iterations": history, "blocks": blocks_report, "peak_live": peak,
            "edges": [{"pair": list(edge), "line": line, "reason": reason}
                      for edge, (line, reason) in sorted(edge_reason.items())],
            "simplify": stack, "homes": dict(sorted(homes.items())), "spill_slots": slots}
