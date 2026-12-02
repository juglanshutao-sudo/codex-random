"""Read the certificate algebraically, independently of BFS representative choices."""
from math import prod
from core import MAX_NODES, Invalid, inverse, require, then


def interpret(nodes, moves, ident, budget):
    require(type(nodes) is list and 1 <= len(nodes) <= MAX_NODES and nodes[0] == ["id"], "bad word table")
    values = []
    for i, row in enumerate(nodes):
        budget.tick()
        require(type(row) is list and row and type(row[0]) is str, "bad word instruction")
        op, *args = row
        if op == "id":
            require(i == 0 and not args, "bad identity")
            value = ident
        elif op == "move":
            require(len(args) == 1 and type(args[0]) is str and args[0] in moves, "unknown original move")
            value = moves[args[0]]
        else:
            require(op in ("inv", "then") and len(args) == (1 if op == "inv" else 2)
                    and all(type(x) is int and 0 <= x < i for x in args), "bad DAG reference")
            if op == "inv":
                value = inverse(values[args[0]])
            else:
                value = then(values[args[0]], values[args[1]])
        values.append(value)
    return values


def strip(residual, first, transversals, budget):
    for base in range(first, len(transversals)):
        budget.tick()
        undo = transversals[base].get(residual[base])
        require(undo is not None, "Schreier residue fails lower orbit")
        residual = then(residual, undo)
    return residual


def verify(points, moves, proof, budget):
    require(type(proof) is dict and set(proof) == {"format", "words", "levels"}
            and proof["format"] == "move-sieve/1", "invalid chain format")
    ident = tuple(range(len(points)))
    values = interpret(proof["words"], moves, ident, budget)
    levels = proof["levels"]
    require(type(levels) is list and len(levels) == len(points), "incomplete base")
    def word(i):
        require(type(i) is int and 0 <= i < len(values), "word reference outside table")
        return values[i]

    tables, generators, undos = [], [], []
    for base, level in enumerate(levels):
        require(type(level) is dict and set(level) == {"gens", "reps"}, "bad level")
        refs = level["gens"]
        require(type(refs) is list and len(refs) <= len(values), "bad generator list")
        budget.tick(len(refs))
        gens = {word(i) for i in refs}
        require(len(gens) == len(refs) and ident not in gens, "redundant generator")
        refs = level["reps"]
        require(type(refs) is list and len(refs) == len(points), "bad transversal size")
        reps = {x: word(i) for x, i in enumerate(refs) if i is not None}
        require(reps.get(base) == ident, "base needs identity representative")
        for x, t in reps.items():
            require(t[:base] == ident[:base] and t[base] == x, "representative has wrong image or prefix")
        require(all(g[:base] == ident[:base] for g in gens), "generator moves earlier base")
        tables.append(reps)
        undos.append({x: inverse(t) for x, t in reps.items()})
        generators.append(gens)

    expected = set(moves.values()) - {ident}
    for base, (reps, gens) in enumerate(zip(tables, generators)):
        require(expected == gens, f"wrong stabilizer generators at layer {base}")
        # All representatives are original-move words fixing the preceding base,
        # hence in this stabilizer by induction from the root. Closure proves
        # no orbit point is missing. Schreier's lemma gives the next generators.
        expected = set()
        for x, t in reps.items():
            for g in gens:
                budget.tick()
                y = g[x]
                require(y in reps, "orbit not closed")
                h = then(then(t, g), undos[base][y])
                if h != ident and h not in expected:
                    require(strip(h, base + 1, undos, budget) == ident, "terminal residue")
                    expected.add(h)
    require(not expected, "terminal stabilizer is nontrivial")
    return values, tables, prod(len(table) for table in tables)


def query(points, target, proof, checked):
    values, tables, order = checked
    residual = target
    trace, factors = [], []
    for base, reps in enumerate(tables):
        image = residual[base]
        trace.append({"base": points[base], "image": points[image],
                      "orbit": [points[i] for i in reps]})
        if image not in reps:
            return {"status": "unreachable", "order": order, "trace": trace}
        factors.append(proof["levels"][base]["reps"][image])
        residual = then(residual, inverse(reps[image]))
    ident = tuple(range(len(points)))
    require(residual == ident, "target failed terminal sift")
    roots = [w for w in reversed(factors) if w]
    playback = ident
    for root in roots:
        playback = then(playback, values[root])
    require(playback == target, "factor program misses target")
    return {"status": "reachable", "order": order, "trace": trace, "program": roots}


def playback(nodes, roots, limit, budget):
    """Signed expansion in execution order; omit zero-length subtrees."""
    nonempty = []
    for row in nodes:
        op, *args = row
        if op == "move":
            value = True
        elif op == "id":
            value = False
        else:
            value = any(nonempty[i] for i in args)
        nonempty.append(value)
    stack = [(i, False) for i in reversed(roots)]
    result = []
    while stack:
        budget.tick()
        i, rev = stack.pop()
        if not nonempty[i]:
            continue
        op, *args = nodes[i]
        if op == "move":
            if len(result) == limit:
                return result, False
            result.append({"move": args[0], "direction": -1 if rev else 1})
        elif op == "inv":
            stack.append((args[0], not rev))
        elif op == "then":
            for child in (args if rev else reversed(args)):
                stack.append((child, rev))
    return result, True
