"""Demand-driven backward slice of one observable from an actual Machine trajectory."""
from collections import deque
from functools import lru_cache
from itertools import islice

from language import Diagnostic, Expr
from machine import Machine, Undefined, encode, value


def decode(v):
    return Undefined(frozenset(v["undefined"])) if isinstance(v, dict) else v


def explain(node, frames, stream, tick):
    groups = {name: group for group, names in (
        ("inputs", node.inputs), ("outputs", node.outputs), ("locals", node.locals)
    ) for name in names}
    if stream not in groups:
        raise Diagnostic(f"unknown stream {stream!r}; choose from {', '.join(groups)}")
    if tick < 0:
        raise Diagnostic("requested tick must be nonnegative")
    machine = Machine(node)
    rows = [machine.step(frame) for frame in islice(frames, tick + 1)]
    if len(rows) <= tick:
        raise Diagnostic(f"requested tick {tick}; trace contains {len(rows)} ticks")

    @lru_cache(maxsize=None)
    def context(t):
        row = rows[t]
        env = {n: decode(v) for group in ("inputs", "outputs", "locals") for n, v in row[group].items()}
        cells = {site: decode(cell["read"]) for site, cell in row["cells"].items()}
        return env, cells

    def observed(expr, t):
        env, cells = context(t)
        return value(expr, env, cells, t == 0)

    queue = deque()
    indices = {}

    def locate(item, t):
        # Variable references converge on the same stream fact even across consumers.
        if isinstance(item, Expr) and item.op == "name":
            item = item.token.text
        key = ("stream", item, t) if isinstance(item, str) else ("expression", item.token.at, t)
        if key not in indices:
            indices[key] = len(indices) + 1
            queue.append((indices[key], item, t))
        return indices[key]

    root = locate(stream, tick)
    facts = []
    while queue:
        fact_id, item, t = queue.popleft()
        if isinstance(item, str):
            expr = node.equations.get(item)
            label = item
            result = rows[t][groups[item]][item]
        else:
            expr = item
            label = f"{expr.token.text}[{expr.token.at}]"
            result = encode(observed(expr, t))
        fact = {"id": fact_id, "label": label, "tick": t, "value": result,
                "operation": expr.op if expr else "input", "dependencies": []}
        facts.append(fact)
        if expr is None:
            continue
        fact["at"] = expr.token.at
        op, args = expr.op, expr.args
        if op == "name":
            edges = [("alias", expr.token.text, t)]
        elif op == "pre":
            edges = [("previous sample", args[0], t - 1)] if t else []
            if not t:
                fact["origin"] = "no prior tick"
        elif op == "->":
            edges = [("initial", args[0], t)] if t == 0 else [("later", args[1], t)]
        elif op == "if":
            edges = [("condition", args[0], t)]
            cond = observed(args[0], t)
            if not isinstance(cond, Undefined):
                edges.append(("then" if cond else "else", args[1 if cond else 2], t))
        else:
            edges = [(f"operand {i}", arg, t) for i, arg in enumerate(args, 1)]
        for role, child, dependency_tick in edges:
            fact["dependencies"].append({"role": role, "fact": locate(child, dependency_tick)})
    return {"node": node.name, "root": root, "facts": facts}
