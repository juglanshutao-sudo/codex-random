"""Independent CPython oracle: fixed native except* blocks and prefix replays."""
import builtins


class NeverRaised(Exception):
    pass


def native_tree(node, ids):
    if "group" in node:
        return ExceptionGroup(node["group"], [native_tree(c, ids) for c in node["children"]])
    exc = getattr(builtins, node["type"])(node["message"])
    ids[exc] = node["id"]
    return exc


def encode(exc, ids):
    if exc is None:
        return None
    if isinstance(exc, ExceptionGroup):
        return {"group": exc.message, "children": [encode(c, ids) for c in exc.exceptions]}
    return {"id": ids[exc], "type": type(exc).__name__, "message": exc.args[0]}


def dispatch(tree, rules, *, inspect_routes=False):
    if len(rules) > 4:
        raise ValueError("the independent native fixture supports four slots")
    ids = {}
    root = native_tree(tree, ids)
    types = [(NeverRaised,)] * 4
    actions = [None] * 4
    hits = [None] * 4
    new = [None] * 4
    for i, rule in enumerate(rules):
        types[i] = tuple(getattr(builtins, t) for t in rule["types"])
        actions[i] = rule["action"]
        if actions[i] == "raise_new":
            new[i] = native_tree(rule["exception"], ids)

    remainder = None
    final = None
    emissions = {}
    routes = []
    try:
        try:
            raise root
        except* types[0] as part:
            hits[0] = encode(part, ids)
            if actions[0] == "reraise":
                raise
            if actions[0] == "raise_matched":
                emissions[part] = rules[0]
                raise part
            if actions[0] == "raise_new":
                emissions[new[0]] = rules[0]
                raise new[0]
        except* types[1] as part:
            hits[1] = encode(part, ids)
            if actions[1] == "reraise":
                raise
            if actions[1] == "raise_matched":
                emissions[part] = rules[1]
                raise part
            if actions[1] == "raise_new":
                emissions[new[1]] = rules[1]
                raise new[1]
        except* types[2] as part:
            hits[2] = encode(part, ids)
            if actions[2] == "reraise":
                raise
            if actions[2] == "raise_matched":
                emissions[part] = rules[2]
                raise part
            if actions[2] == "raise_new":
                emissions[new[2]] = rules[2]
                raise new[2]
        except* types[3] as part:
            hits[3] = encode(part, ids)
            if actions[3] == "reraise":
                raise
            if actions[3] == "raise_matched":
                emissions[part] = rules[3]
                raise part
            if actions[3] == "raise_new":
                emissions[new[3]] = rules[3]
                raise new[3]
        except* Exception as rest:
            remainder = encode(rest, ids)
            raise
    except Exception as end:
        final = encode(end, ids)
        if inspect_routes:
            def emitted_by(branch):
                if branch in emissions:
                    return emissions[branch]
                # CPython may derive another group for a whole-root explicit raise.
                # The original leaf objects, order and full group shape still identify that route.
                if isinstance(branch, ExceptionGroup):
                    observed = encode(branch, ids)
                    for exc, rule in emissions.items():
                        if rule["action"] == "raise_matched" and encode(exc, ids) == observed:
                            return rule
                return None

            branches = [(end, [])]
            if isinstance(end, ExceptionGroup) and emitted_by(end) is None:
                if any(emitted_by(child) is not None for child in end.exceptions):
                    branches = [(child, [i]) for i, child in enumerate(end.exceptions)]
            for branch, path in branches:
                rule = emitted_by(branch)
                context = encode(branch.__context__, ids)
                source = context if rule and rule["action"] == "raise_new" else encode(branch, ids)
                routes.append({"final_path": path, "kind": rule["action"] if rule else "original_projection",
                               "handler": rule["id"] if rule else None, "context": context,
                               "source_ids": [n["id"] for n, _ in walk(source)]})
    return hits[:len(rules)], remainder, final, routes


def walk(tree, path=()):
    if tree is None:
        return
    if "group" in tree:
        for i, child in enumerate(tree["children"]):
            yield from walk(child, (*path, i))
    else:
        yield tree, list(path)


def trace(doc, *, explain=False):
    tree, rules = doc["tree"], doc["handlers"]
    hits, tail, final, routes = dispatch(tree, rules, inspect_routes=explain)
    origins = {n["id"]: {"id": n["id"], "origin": "original", "path": p, "handler": None,
                          "outcome": "unmatched"} for n, p in walk(tree)}
    steps = []
    for i, rule in enumerate(rules):
        after = tail if i == len(rules) - 1 else dispatch(tree, rules[:i+1])[1]
        hit = hits[i]
        steps.append({"handler": rule["id"], "action": rule["action"], "executed": hit is not None,
                      "matched": hit, "remaining": after})
        for n, _ in walk(hit):
            row = origins[n["id"]]
            row["handler"] = rule["id"]
            row["outcome"] = {"swallow": "swallowed", "reraise": "reraised",
                              "raise_matched": "explicitly_raised", "raise_new": "replaced"}[rule["action"]]
        if hit is not None and rule["action"] == "raise_new":
            key = rule["exception"]["id"]
            origins[key] = {"id": key, "origin": "handler", "handler": rule["id"], "path": None,
                            "outcome": "raised_new"}
    result = {"steps": steps, "final": final, "status": "handled" if final is None else "propagated",
              "leaves": list(origins.values())}
    if explain:
        result["propagation"] = routes
    return result
