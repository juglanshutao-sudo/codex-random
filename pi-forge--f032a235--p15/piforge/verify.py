"""Check an independently supplied certificate without invoking the solver or its RREF."""
from .minor import minor
from .model import expect, formula, keys, names, parse, rational, wire


def verify(raw, cert):
    model = parse(raw)
    keys(cert, ("schema", "dimensions", "variables", "D", "rank", "nullity", "pivots",
                "B", "formulas", "D_minor", "B_minor"))
    expect(cert["schema"] == "pi-forge/1", "unsupported certificate schema")
    expect(cert["dimensions"] == model.dimensions and cert["variables"] == model.variables,
           "certificate names/order disagree with input")
    expect(cert["D"] == wire(model.matrix), "D disagrees with input powers")
    n, d = len(model.variables), len(model.dimensions)
    r, k = cert["rank"], cert["nullity"]
    expect(type(r) is int and type(k) is int and 0 <= r <= min(n, d) and k == n-r,
           "invalid rank/nullity")
    pivots = names(cert["pivots"], "pivots")
    expect(len(pivots) == r and set(pivots) <= set(model.variables), "invalid pivot names")
    expect(model.repeating is None or pivots == model.repeating, "pivots disagree with input")
    B = cert["B"]
    expect(isinstance(B, list) and len(B) == n and
           all(isinstance(row, list) and len(row) == k for row in B), "invalid B shape")
    B = [[rational(x) for x in row] for row in B]
    groups = list(zip(*B))
    expect(cert["formulas"] == [formula(model.variables, group) for group in groups],
           "formulas disagree with B")
    for i, row in enumerate(model.matrix):
        for j, group in enumerate(groups):
            expect(sum(a*b for a, b in zip(row, group)) == 0,
                   f"D*B nonzero at dimension {model.dimensions[i]}, group {j+1}")

    def check_minor(label, matrix, cols):
        witness = cert[label]
        keys(witness, ("rows", "det"))
        idx = witness["rows"]
        expect(isinstance(idx, list) and len(idx) == len(cols) and
               all(type(i) is int and 0 <= i < len(matrix) for i in idx) and
               len(set(idx)) == len(idx), f"{label}: invalid row indices")
        value = minor(matrix, idx, cols)
        expect(value != 0 and value == rational(witness["det"]), f"{label}: invalid determinant")

    check_minor("D_minor", model.matrix, [model.variables.index(name) for name in pivots])
    check_minor("B_minor", B, list(range(k)))
    return {"verified": True, "rank": r, "nullity": k, "field": "Q"}
