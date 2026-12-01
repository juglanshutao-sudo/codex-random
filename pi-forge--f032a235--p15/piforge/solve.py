from .algebra import columns, kernel, reduce_rows
from .minor import minor
from .model import Invalid, expect, formula, parse, power_vector, wire


def derive(raw):
    model = parse(raw)
    D, variables = model.matrix, model.variables
    n = len(variables)
    order = list(range(n))
    if model.repeating is not None:
        repeats = [variables.index(name) for name in model.repeating]
        selected, relations = kernel(columns(D, repeats), list(range(len(repeats))))
        if relations:
            raise Invalid("dependent repeating variables: dimensionless product " +
                          formula(model.repeating, relations[0]) + " witnesses dependence")
        _, pivots = reduce_rows(D, n)
        expect(len(selected) == len(pivots),
               f"need {len(pivots)} independent repeating variables, got {len(selected)}")
        order = repeats + [j for j in order if j not in repeats]
    pivot, vectors = kernel(D, order)
    r = len(pivot)
    B = [[vector[i] for vector in vectors] for i in range(n)]
    # Independent rows for a nonzero r x r minor of D[:,pivot].
    _, d_rows = reduce_rows([[row[j] for row in D] for j in pivot], len(D))
    free = [j for j in range(n) if j not in pivot]
    return {
        "schema": "pi-forge/1", "dimensions": model.dimensions, "variables": variables,
        "D": wire(D), "rank": r, "nullity": n-r, "pivots": [variables[j] for j in pivot],
        "B": wire(B), "formulas": [formula(variables, v) for v in vectors],
        "D_minor": {"rows": d_rows, "det": str(minor(D, d_rows, pivot))},
        "B_minor": {"rows": free, "det": str(minor(B, free, range(n-r)))},
    }


def check_product(raw, powers):
    """Check a named product and, if dimensionless, recover its basis coordinates."""
    model = parse(raw)
    certificate = derive(raw)
    exponents = power_vector(powers, model.variables)
    residual = [sum(a*b for a, b in zip(row, exponents)) for row in model.matrix]
    matched = all(x == 0 for x in residual)
    report = {"formula": formula(model.variables, exponents), "dimensionless": matched,
              "residual": dict(zip(model.dimensions, map(str, residual)))}
    if matched:
        free = certificate["B_minor"]["rows"]
        # The generated basis has a positive diagonal block on its free-variable rows.
        report["basis_powers"] = [str(exponents[i] / int(certificate["B"][i][j]))
                                  for j, i in enumerate(free)]
    return report
