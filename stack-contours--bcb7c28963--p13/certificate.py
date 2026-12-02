"""Independent checker for the minimality proof and its two bytecode witnesses."""
from language import Problem, parse
from machine import inspect_code


def verify(package):
    keys = {"format", "source", "proof", "left", "optimal"}
    if type(package) is not dict or set(package) != keys or package["format"] != "stack-contours/1":
        raise Problem("invalid stack-contours/1 package fields or version")
    nodes = parse(package["source"])
    proof = package["proof"]
    if type(proof) is not list or len(proof) != len(nodes):
        raise Problem("proof length differs from syntax tree")
    # Canonical integers avoid hashing deep Python tuples or comparing hashes alone.
    intern, shapes = {}, []
    for i, node in enumerate(nodes):
        key = (node.op, node.value, *(shapes[c] for c in node.children))
        shapes.append(intern.setdefault(key, len(intern)))
        row = proof[i]
        fields = {"min", "left"}
        if len(node.children) == 2:
            fields |= {"lr", "rl"}
        if type(row) is not dict or set(row) != fields or any(type(v) is not int for v in row.values()):
            raise Problem(f"node {i}: malformed proof row")
        if not node.children:
            correct = row["min"] == row["left"] == 1
        elif len(node.children) == 1:
            child = proof[node.children[0]]
            correct = row["min"] == child["min"] and row["left"] == child["left"]
        else:
            l, r = (proof[c] for c in node.children)
            # Independent equal-rank rule for the optimal lower bound.
            minimum = l["min"] + 1 if l["min"] == r["min"] else max(l["min"], r["min"])
            correct = (row["min"] == minimum and row["lr"] == max(l["min"], 1 + r["min"])
                       and row["rl"] == max(r["min"], 1 + l["min"])
                       and row["left"] == max(l["left"], 1 + r["left"]))
        if not correct:
            raise Problem(f"node {i}: invalid lower bound or child-order costs")
    for mode, field in (("left", "left"), ("optimal", "min")):
        code = package[mode]
        heights = inspect_code(code)
        if max(heights) != proof[-1][field]:
            raise Problem(f"{mode} peak disagrees with proof")
        stack = []
        for pc, ins in enumerate(code):
            op = ins[0]
            if op in ("LOAD", "PUSH"):
                key = (op, ins[1])
            elif op in ("NEG", "POS"):
                key = (op, "", stack.pop())
            else:
                second, first = stack.pop(), stack.pop()
                if op.startswith("R"):
                    if mode == "left":
                        raise Problem(f"left pc {pc}: reverse operator in fixed order")
                    op, first, second = op[1:], second, first
                key = (op, "", first, second)
            if key not in intern:
                raise Problem(f"{mode} pc {pc}: subtree differs from source")
            stack.append(intern[key])
        if stack != [shapes[-1]]:
            raise Problem(f"{mode}: final symbolic result differs from source")
    return nodes
