"""Dense relation matrices, rows in caller order, columns in callee order."""
from collections import defaultdict
from language import digest, require

SCHEMA = "descent-seal/2"


def relation(param, arg, positive, schema):
    if arg == {"pred": param}:
        return "<"
    if arg == param:
        return "="
    if schema == SCHEMA and arg == 0:
        return "<" if param in positive else "="
    return "."


def generators(source, schema=SCHEMA):
    edges = []
    for name, fn in sorted(source["functions"].items()):
        def visit(node, site, positive):
            if "if0" in node:
                visit(node["zero"], site + ".z", positive)
                visit(node["positive"], site + ".p", positive | {node["if0"]})
            elif "call" in node:
                rows = []
                for p in fn["params"]:
                    rows.append("".join(relation(p, a, positive, schema)
                                        for a in node["args"]))
                edges.append((site, name, node["call"], tuple(rows)))
        visit(fn["body"], name, set())
    return edges


def multiply(left, right, width):
    result = []
    for row in left:
        chars = []
        for col in range(width):
            best = "."
            for k, a in enumerate(row):
                b = right[k][col]
                if "." in (a, b):
                    continue
                if "<" in (a, b):
                    best = "<"
                    break
                best = "="
            chars.append(best)
        result.append("".join(chars))
    return tuple(result)


def analyze(source, budget):
    require(1 <= budget <= 100000, "budget must be 1..100000")
    functions = source["functions"]
    widths = {name: len(fn["params"]) for name, fn in functions.items()}
    edges = generators(source)
    outgoing = defaultdict(list)
    for edge in edges:
        outgoing[edge[1]].append(edge)
    records, points = [], {}
    pairs = 0

    def insert(src, dst, rows, prefix, site):
        key = (src, dst, rows)
        if key not in points:
            if len(points) >= budget:
                raise OverflowError
            points[key] = len(records)
            records.append({"from": src, "to": dst, "matrix": list(rows), "prefix": prefix, "site": site})

    header = {"schema": SCHEMA, "source_sha256": digest(source)}
    try:
        for site, src, dst, rows in edges:
            insert(src, dst, rows, None, site)
        # BFS with right extensions enumerates all nonempty words in the generators.
        for i, record in enumerate(records):
            for site, _, dst, rows in outgoing[record["to"]]:
                pairs += 1
                result = multiply(record["matrix"], rows, widths[dst])
                insert(record["from"], dst, result, i, site)
    except OverflowError:
        return {**header, "status": "budget", "retained": len(records), "budget": budget,
                "sites": len(edges), "extensions_tried": pairs}
    loops = []
    for i, r in enumerate(records):
        rows = tuple(r["matrix"])
        if r["from"] == r["to"] and multiply(rows, rows, widths[r["to"]]) == rows:
            loops.append({"node": i, "strict": [j for j, row in enumerate(rows) if row[j] == "<"]})
    bad = next((loop["node"] for loop in loops if not loop["strict"]), None)
    return {**header, "status": "proved" if bad is None else "unproved", "nodes": records,
            "loops": loops, "witness": bad}


def path(cert, index):
    require(0 <= index < len(cert["nodes"]), "matrix number out of range")
    result = []
    while index is not None:
        row = cert["nodes"][index]
        result.append((index, row))
        index = row["prefix"]
    return reversed(result)
