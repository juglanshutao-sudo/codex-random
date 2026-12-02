"""Independent interval-quantifier oracle over all short two-proposition traces."""
import itertools
import json

from logic import Evaluation, parse


def direct(expr, trace, i):
    if isinstance(expr, str):
        if expr in ("true", "false"):
            return expr == "true"
        return expr in trace[i]
    op, a = expr[:2]
    def left(j):
        return direct(a, trace, j)
    if op == "!":
        return not left(i)
    if op == "X":
        return i + 1 < len(trace) and left(i + 1)
    if op == "F":
        return any(left(j) for j in range(i, len(trace)))
    if op == "G":
        return all(left(j) for j in range(i, len(trace)))
    def right(j):
        return direct(expr[2], trace, j)
    if op == "U":
        return any(right(j) and all(left(k) for k in range(i, j))
                   for j in range(i, len(trace)))
    if op == "&":
        return left(i) and right(i)
    if op == "|":
        return left(i) or right(i)
    if op == "->":
        return not left(i) or right(i)
    raise AssertionError(op)


def spell(expr):
    if isinstance(expr, str):
        return expr
    if len(expr) == 2:
        return f"{expr[0]} ({spell(expr[1])})"
    return f"({spell(expr[1])} {expr[0]} {spell(expr[2])})"


def corpus():
    seeds = ["p", "q", "true", "false"]
    seeds.extend((op, atom) for op in ("!", "X", "F", "G") for atom in ("p", "q"))
    seeds.extend((op, a, b) for op in ("U", "&", "|", "->")
                 for a, b in itertools.product(("p", "q"), repeat=2))
    return seeds + [(op, expr) for op in ("!", "X", "F", "G") for expr in seeds] + [
        ("U", ("U", "p", "q"), ("!", "p")), ("U", "q", ("U", "p", ("X", "q"))),
        ("G", ("->", "p", ("U", ("!", "q"), ("X", "q")))),
        ("F", ("&", ("X", "p"), ("G", ("->", "q", ("F", "p"))))),
    ]


def main():
    formulas = list(dict.fromkeys(corpus()))
    cases = []
    alphabet = [set(), {"p"}, {"q"}, {"p", "q"}]
    for n in range(1, 5):
        cases.extend(itertools.product(alphabet, repeat=n))
    positions = replays = 0
    for expr in formulas:
        nodes, root = parse(spell(expr))
        for trace in cases:
            evaluation = Evaluation(nodes, trace)
            for at in range(len(trace)):
                expected = direct(expr, trace, at)
                assert bool(evaluation.values[root][at]) == expected, (expr, trace, at)
                positions += 1
                if len(trace) > 2:
                    continue
                # Adversarially complement every unconstrained p/q observation,
                # keep only asserted leaves and length, then recompute from scratch.
                altered = [{"p", "q"} - event for event in trace]
                proof = list(evaluation.proof(root, at))
                cells = {(step["node"], step["at"]): step["value"] for step in proof}
                assert len(cells) == len(proof)
                for step in proof:
                    for child in step["children"]:
                        for pos in range(child["from"], child["to"] + 1):
                            assert cells[(child["node"], pos)] == child["value"]
                    node = nodes[step["node"]]
                    if node.op == "atom":
                        update = altered[step["at"]]
                        if step["value"]:
                            update.add(node.text)
                        else:
                            update.discard(node.text)
                assert direct(expr, altered, at) == expected, (expr, trace, at, proof)
                replays += 1
    print(json.dumps({"formulas": len(formulas), "traces": len(cases),
                      "direct_comparisons": positions, "proof_replays": replays,
                      "mismatches": 0}, indent=2))


if __name__ == "__main__":
    main()
