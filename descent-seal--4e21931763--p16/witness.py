"""Feasibility of one selected syntactic call path over unbounded naturals."""
from collections import defaultdict, deque


def call_detail(source, site):
    name, *steps = site.split(".")
    fn = source["functions"][name]
    body = fn["body"]
    guards = []
    for step in steps:
        positive = step == "p"
        guards.append((body["if0"], positive))
        body = body["positive" if positive else "zero"]
    return name, fn["params"], guards, body


def formula(expr):
    return f"pred({expr['pred']})" if isinstance(expr, dict) else str(expr)


def advance(expr, env):
    # A symbolic value is x[origin]+offset, or a constant when origin is None.
    if type(expr) is int:
        return None, expr
    if isinstance(expr, str):
        return env[expr]
    origin, offset = env[expr["pred"]]
    return origin, offset - 1


def traverse(details, arity, laps):
    state = [(i, 0) for i in range(arity)]
    lows, highs = [0] * arity, [None] * arity
    for lap in range(1, laps + 1):
        for site, (_, params, guards, body) in details:
            env = dict(zip(params, state))
            for param, positive in guards:
                origin, offset = env[param]
                failed = False
                if origin is None:
                    failed = (offset > 0) != positive
                elif positive:
                    lows[origin] = max(lows[origin], 1 - offset)
                else:
                    bound = -offset
                    lows[origin] = max(lows[origin], bound)
                    previous = highs[origin]
                    highs[origin] = bound if previous is None else min(bound, previous)
                if origin is not None and highs[origin] is not None:
                    failed = lows[origin] > highs[origin]
                if failed:
                    op = "> 0" if positive else "= 0"
                    return None, f"lap {lap}, site {site} requires {param} {op}"
            state = [advance(arg, env) for arg in body["args"]]
    return (lows, highs, state), None


def fixed_point(lows, highs, outputs):
    """Solve x_i = x_j + offset or x_i = constant, with integer box bounds."""
    links = defaultdict(list)
    lows, highs = lows[:], highs[:]
    for i, (j, offset) in enumerate(outputs):
        if j is None:
            lows[i] = max(lows[i], offset)
            highs[i] = offset if highs[i] is None else min(highs[i], offset)
        else:
            links[j].append((i, offset))
            links[i].append((j, -offset))
    result = [None] * len(outputs)
    for root in range(len(outputs)):
        if result[root] is not None:
            continue
        delta = {root: 0}
        todo = deque([root])
        while todo:
            current = todo.popleft()
            for target, weight in links[current]:
                value = delta[current] + weight
                if target in delta and delta[target] != value:
                    return None
                if target not in delta:
                    delta[target] = value
                    todo.append(target)
        offset = max(lows[i] - d for i,d in delta.items())
        if any(highs[i] is not None and offset + d > highs[i] for i,d in delta.items()):
            return None
        for i, d in delta.items():
            result[i] = offset + d
    return result


def diagnose(source, sites):
    details = [(site, call_detail(source, site)) for site in sites]
    entry, params, _, _ = details[0][1]
    results = {"entry": entry, "path": sites}
    first = None
    for laps, label in [(1, "one_lap"), (2, "two_laps")]:
        state, conflict = traverse(details, len(params), laps)
        if laps == 1:
            first = state
        results[label] = {"feasible": state is not None}
        if state is None:
            results[label]["conflict"] = conflict
        else:
            results[label]["example"] = state[0]
    fixed = None if first is None else fixed_point(*first)
    results["fixed_point"] = fixed
    if fixed is not None:
        # Re-run actual source branches at the proposed concrete state before reporting it.
        name, values = entry, fixed
        for site, _ in details:
            fn = source["functions"][name]
            env = dict(zip(fn["params"], values))
            actual, term = name, fn["body"]
            while "if0" in term:
                positive = env[term["if0"]] > 0
                actual += ".p" if positive else ".z"
                term = term["positive" if positive else "zero"]
            if actual != site or "call" not in term:
                raise RuntimeError("symbolic solution disagrees with concrete branch")
            def concrete(arg):
                if isinstance(arg, str):
                    return env[arg]
                if isinstance(arg, dict):
                    return env[arg["pred"]] - 1
                return arg
            values = [concrete(a) for a in term["args"]]
            name = term["call"]
        if (name, values) != (entry, fixed):
            raise RuntimeError("symbolic solution does not return to its initial state")
    return results
