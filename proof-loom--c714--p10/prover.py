"""Backwards cut-free proof search. An open atomic leaf supplies a total witness."""
from syntax import atoms, parse, show

RULES = {"!": "not", "&": "and", "|": "or", "->": "imp"}
MAX_NODES = 20000


def expand(left, right, side, chosen):
    op, *parts = chosen
    if side == "L":
        rest = left - {chosen}
        if op == "!":
            return [(rest, right | {parts[0]})]
        a, b = parts
        if op == "&":
            return [(rest | {a, b}, right)]
        if op == "|":
            return [(rest | {a}, right), (rest | {b}, right)]
        return [(rest, right | {a}), (rest | {b}, right)]
    rest = right - {chosen}
    if op == "!":
        return [(left | {parts[0]}, rest)]
    a, b = parts
    if op == "&":
        return [(left, rest | {a}), (left, rest | {b})]
    if op == "|":
        return [(left, rest | {a, b})]
    return [(left | {a}, rest | {b})]


def solve(text, budget=MAX_NODES):
    formula = parse(text)
    names = sorted(atoms(formula))
    visited = 0

    def search(left, right):
        nonlocal visited
        visited += 1
        if visited > budget:
            raise ValueError(f"search budget exhausted after {budget} nodes; verdict unknown")
        common = left & right
        if common:
            return {"rule": "id", "focus": show(min(common)), "children": []}, None
        choices = [(side, term) for side, context in (("L", left), ("R", right))
                   for term in context if len(term) > 1]
        if not choices:
            return None, {name: (name,) in left for name in names}

        def priority(choice):
            side, term = choice
            forks = (side == "L" and term[0] in {"|", "->"}) or (side == "R" and term[0] == "&")
            return forks, side, term

        side, chosen = min(choices, key=priority)
        children = []
        for before, after in expand(left, right, side, chosen):
            proof, witness = search(before, after)
            if witness is not None:
                return None, witness
            children.append(proof)
        return {"rule": RULES[chosen[0]] + side, "focus": show(chosen), "children": children}, None

    root, witness = search(set(), {formula})
    result = {"format": "proof-loom/1", "formula": text}
    if witness is not None:
        return dict(result, kind="countermodel", assignment=witness)
    return dict(result, kind="proof", root=root)
