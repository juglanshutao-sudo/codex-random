"""Explain one coefficient using multiplication traces and a second computation."""
from fractions import Fraction as Q

import oracle

FORMAT = "wedge-coordinate/1"


def terms_on_blade(trace, names):
    """Only events accumulating into this coordinate (including a zero final sum)."""
    return [event for event in trace if event.get("blade") == names and "delta" in event]


def pullback_rows(spec, in_form, target_basis, columns, names, trace):
    contributions = []
    totals = {}
    products = {}
    for event in terms_on_blade(trace, names):
        stage = event["stage"]
        if "collect" in stage:
            totals[tuple(stage["collect"])] = Q(event["delta"])
        elif stage["substitute"] == stage["origin"][-1]:
            products.setdefault(tuple(stage["origin"]), []).append(
                {k: event[k] for k in ("factors", "inversions", "delta", "before", "after")})

    for row_indices, q in sorted(in_form.items()):
        if len(row_indices) != len(columns):
            continue
        origin = tuple(target_basis[i] for i in row_indices)
        matrix = [[str(Q(spec["matrix"][i][j])) for j in columns] for i in row_indices]
        minor = oracle.determinant(matrix)
        delta = q * minor
        computed = totals.get(origin, Q(0))
        last = products.get(origin, [])
        # For degree zero the scalar is the initial accumulator, with no products.
        from_products = sum((Q(event["delta"]) for event in last), Q(0)) if origin else q
        if delta != computed or computed != from_products:
            raise ValueError(f"来源 {origin} 的子式与代入轨迹不同")
        contributions.append(dict(origin=list(origin), weight=str(q), matrix=matrix,
                                  minor=str(minor), products=last, delta=str(delta),
                                  trace_delta=str(computed)))
    return contributions


def wedge_rows(left, right, basis, columns, names, trace):
    products = {(tuple(e["factors"][0][1]), tuple(e["factors"][1][1])): e
                for e in terms_on_blade(trace, names)}
    contributions = []
    selected = set(columns)
    for a, v in sorted(left.items()):
        if not selected.issuperset(a):
            continue
        b = tuple(i for i in columns if i not in a)
        if b not in right:
            continue
        w = right[b]
        _, sign = oracle.reorder(a + b)
        a_names, b_names = [basis[i] for i in a], [basis[i] for i in b]
        event = products.get((tuple(a_names), tuple(b_names)))
        delta = v * w * sign
        if event is None or delta != Q(event["delta"]):
            raise ValueError("因子的相邻换位复算与楔积轨迹不同")
        contributions.append(dict(left=[str(v), a_names], right=[str(w), b_names],
                                  swaps=event["inversions"], delta=str(delta),
                                  trace_delta=event["delta"]))
    return contributions


def coordinate(book, report, cell_id, names):
    if not isinstance(cell_id, str) or not isinstance(names, list):
        raise ValueError("基片查询需要单元名与基名数组")
    source = next((cell for cell in book["cells"] if cell["id"] == cell_id), None)
    if source is None:
        raise ValueError(f"找不到单元 {cell_id!r}")
    op = source["op"]
    if op not in ("wedge", "pullback"):
        raise ValueError("基片查询适用于 wedge 和 pullback 单元")
    cell = next(c for c in report["cells"] if c["id"] == cell_id)
    basis = book["spaces"][cell["space"]]
    if any(n not in basis for n in names):
        raise ValueError(f"此空间可选的基名为 {basis!r}")
    columns = tuple(basis.index(n) for n in names)
    if tuple(sorted(set(columns))) != columns:
        raise ValueError(f"请按 {basis!r} 的顺序给出互异的基名")
    independent = oracle.coefficients(book)
    if op == "pullback":
        spec = book["maps"][source["map"]]
        rows = pullback_rows(spec, independent[source["input"]][1],
                             book["spaces"][spec["to"]], columns, names, cell["trace"])
    else:
        rows = wedge_rows(independent[source["left"]][1], independent[source["right"]][1],
                          basis, columns, names, cell["trace"])
    total = Q(0)
    for row in rows:
        total += Q(row["delta"])
        row["subtotal"] = str(total)
    engine = next((Q(q) for q, b in cell["terms"] if b == names), Q(0))
    if total != engine or total != independent[cell_id][1].get(columns, Q(0)):
        raise ValueError("来源小计与单元最终系数不同")
    return dict(format=FORMAT, cell=cell_id, op=op, space=cell["space"], blade=names,
                contributions=rows, coefficient=str(total))
