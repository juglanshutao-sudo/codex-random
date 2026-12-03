"""Certificates of the complete nonempty-path semigroup."""
from graph import closure, compose
from language import digest, generators, require


def view(g):
    return {"source": g.source, "target": g.target, "rows": list(g.rows)}


def node_view(node):
    g, prefix, edge = node
    return dict(view(g), prefix=prefix, edge=edge)


def path(table, index):
    labels = []
    while index is not None:
        labels.append(table[index]["edge"])
        index = table[index]["prefix"]
    return labels[::-1]


def analyze(program, functions, budget):
    require(1 <= budget <= 2048, "budget must be in 1..2048")
    sizes = {f:len(body["params"]) for f, body in functions.items()}
    edges = generators(functions)
    nodes, omitted = closure(edges, sizes, budget)
    table = [node_view(n) for n in nodes]
    idempotents = []
    witness = None
    for i, (g, _, _) in enumerate(nodes):
        if g.source == g.target and compose(g, g, sizes[g.target]) == g:
            diagonal = [p for j,p in enumerate(functions[g.source]["params"]) if g.rows[j][j] == "<"]
            idempotents.append({"node":i, "strict_diagonal":diagonal})
            if not diagonal and witness is None:
                witness = {"node":i, "path":path(table,i)}
    return {"format":"descent-closure/3", "program_sha256":digest(program),
            "budget":budget, "generators":{k:view(g) for k,g in edges.items()},
            "table":table, "idempotents":idempotents, "witness":witness,
            "omitted":node_view(omitted) if omitted else None,
            "status":"resource-limit" if omitted else "criterion-unproved" if witness else "proved"}
