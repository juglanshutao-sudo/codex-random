"""Interpret a typed tree, optionally recording both sides of every operation."""
from logic import COMPARISONS, Truth, compare, conjunction, disjunction, negate, truth


def operation(node, values, row):
    op = node.op
    if op == "COLUMN":
        return row[node.value]
    if op == "LITERAL":
        return node.value
    if op == "UNKNOWN":
        return Truth.U
    if op in ("TRUE", "FALSE"):
        return truth(op == "TRUE")
    a = values[0]
    if op == "GROUP":
        return a
    if op == "NOT":
        return negate(a)
    if op in ("IS NULL", "IS NOT NULL"):
        return truth((a is None) == (op == "IS NULL"))
    if op == "TEST":
        target = node.value.removeprefix("NOT ")
        expected = {"TRUE": Truth.T, "FALSE": Truth.F, "NULL": Truth.U}[target]
        return truth((a is expected) != node.value.startswith("NOT "))
    b = values[1]
    if op in COMPARISONS:
        return compare(op, a, b)
    if op in ("IS DISTINCT FROM", "IS NOT DISTINCT FROM"):
        return truth((a != b) == (op == "IS DISTINCT FROM"))
    if op == "AND":
        return conjunction(a, b)
    if op == "OR":
        return disjunction(a, b)
    if op in ("BETWEEN", "NOT BETWEEN"):
        result = conjunction(compare(">=", a, b), compare("<=", a, values[2]))
        return negate(result) if op == "NOT BETWEEN" else result
    if op in ("IN", "NOT IN"):
        result = Truth.F
        for item in values[1:]:
            result = disjunction(result, compare("=", a, item))
        return negate(result) if op == "NOT IN" else result
    raise AssertionError(op)


def evaluate(node, row):
    return operation(node, [evaluate(child, row) for child in node.args], row)


def explain(node, row, source):
    evaluated = [explain(child, row, source) for child in node.args]
    result = operation(node, [value for value, _ in evaluated], row)
    trace = {"text": source[node.start:node.end], "op": node.op,
             "value": result.value if isinstance(result, Truth) else result,
             "children": [trace for _, trace in evaluated]}
    return result, trace
