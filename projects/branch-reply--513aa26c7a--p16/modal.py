"""Synthesize a finite Hennessy–Milner property and evaluate it on new models."""
from lts import Invalid, key


def distinguish(left, right, proof):
    """Require a verified failure proof. Every translated pair is true only on its left."""
    if proof["equivalent"]:
        raise Invalid("等价模型之间没有区分公式")
    formulas = []
    unique = {}

    def intern(node, signature):
        if signature not in unique:
            unique[signature] = len(formulas)
            formulas.append(node)
        return unique[signature]

    translated = {}
    nodes = proof["nodes"]
    for i in sorted(range(len(nodes)), key=lambda i: nodes[i]["round"]):
        node = nodes[i]
        from_left = node["side"] == "left"
        graph = left if from_left else right
        action = graph.rows[node["edge"]][1]
        # For a left attack the chosen successor must satisfy every child formula.
        # For a right attack each left reply satisfies at least its own child.
        children = sorted({translated[r["node"]] for r in node["responses"]})
        if len(children) == 1:
            body = children[0]
        else:
            connective = "and" if from_left else "or"
            body = intern({"op": connective, "args": children}, (connective, tuple(children)))
        modal = "diamond" if from_left else "box"
        translated[i] = intern({"op": modal, "action": action, "arg": body},
                               (modal, key(action), body))
    return {"format": "branch-reply/hml-1", "root": translated[0], "nodes": formulas}


def satisfy(graph, formula, subformula=None):
    """Evaluate each shared subformula once. A box holds vacuously at a dead end."""
    if not isinstance(formula, dict) or set(formula) != {"format", "root", "nodes"}:
        raise Invalid("公式字段无效")
    nodes = formula["nodes"]
    if formula["format"] != "branch-reply/hml-1" or not isinstance(nodes, list) or not nodes:
        raise Invalid("公式格式或结点表无效")
    root = formula["root"]
    if type(root) is not int or not 0 <= root < len(nodes):
        raise Invalid("公式根索引无效")
    chosen = root if subformula is None else subformula
    if type(chosen) is not int or not 0 <= chosen < len(nodes):
        raise Invalid("子公式索引无效")

    universe = set(range(len(graph.states)))
    known = []
    for i, node in enumerate(nodes):
        if not isinstance(node, dict):
            raise Invalid(f"公式结点 {i} 无效")
        op = node.get("op")
        if op in ("and", "or") and set(node) == {"op", "args"}:
            children = node["args"]
            if not isinstance(children, list) or any(type(c) is not int or not 0 <= c < i for c in children):
                raise Invalid(f"公式结点 {i} 引用了无效或非前序的子式")
            accepted = universe.copy() if op == "and" else set()
            for child in children:
                if op == "and":
                    accepted.intersection_update(known[child])
                else:
                    accepted.update(known[child])
        elif op in ("diamond", "box") and set(node) == {"op", "arg", "action"}:
            child = node["arg"]
            if type(child) is not int or not 0 <= child < i:
                raise Invalid(f"公式结点 {i} 的后继子式索引无效")
            label = key(node["action"])
            quantifier = any if op == "diamond" else all
            accepted = {state for state, labels in enumerate(graph.matches)
                        if quantifier(e.target in known[child] for e in labels.get(label, ()))}
        else:
            raise Invalid(f"公式结点 {i} 的算子或字段无效")
        known.append(accepted)
    return chosen, known[chosen]
