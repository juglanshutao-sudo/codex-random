"""Validated first-order, total-branching natural-number language."""
from itertools import product
import hashlib
import json
import re
from pathlib import Path

from graph import Graph


class InputError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise InputError(message)


def load_json(path, limit):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"duplicate JSON key: {key}")
            result[key] = value
        return result

    with Path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, f"file exceeds {limit} bytes")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def digest(program):
    data = json.dumps(program, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def identifier(s):
    return isinstance(s, str) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,31}", s)


def natural(x):
    return type(x) is int and x >= 0


def check_expr(expr, params, guard, loc):
    if natural(expr) or (isinstance(expr, str) and expr in params):
        return
    if isinstance(expr, dict):
        if set(expr) == {"any"} and expr["any"] is True:
            return
        if set(expr) == {"pred"}:
            name = expr["pred"]
            require(isinstance(name, str) and name in params and guard.get(name) == "pos",
                    f"{loc}: pred needs a parameter explicitly guarded pos")
            return
    raise InputError(f"{loc}: invalid natural-number expression")


def validate(program):
    require(isinstance(program, dict) and set(program) == {"functions"}, "expected functions")
    functions = program["functions"]
    require(isinstance(functions, dict) and 1 <= len(functions) <= 32,
            "expected 1 to 32 functions")
    total_rules = 0
    for name, body in functions.items():
        require(identifier(name), "invalid function name")
        require(isinstance(body, dict) and set(body) == {"params", "rules"}, f"{name}: fields")
        params, rules = body["params"], body["rules"]
        require(isinstance(params,list) and len(params) <= 8 and all(map(identifier, params))
                and len(set(params)) == len(params), f"{name}: invalid or duplicate parameters")
        require(isinstance(rules,list) and rules, f"{name}: empty rules")
        total_rules += len(rules)
    require(total_rules <= 256, "at most 256 rules")
    for name, body in functions.items():
        for i, rule in enumerate(body["rules"], 1):
            loc = f"{name}#{i}"
            require(isinstance(rule, dict) and set(rule) in (
                {"when", "return"}, {"when", "call", "args"}), f"{loc}: invalid rule fields")
            guard = rule["when"]
            require(isinstance(guard, dict) and all(
                k in body["params"] and v in ("pos", "zero") for k, v in guard.items()),
                f"{loc}: invalid guard")
            if "call" in rule:
                target = rule["call"]
                require(isinstance(target,str) and target in functions, f"{loc}: undefined target")
                exprs = rule["args"]
                require(isinstance(exprs,list) and len(exprs) == len(functions[target]["params"]),
                        f"{loc}: argument count")
            else:
                exprs = [rule["return"]]
            for expr in exprs:
                check_expr(expr, body["params"], guard, loc)
        require(body["rules"][-1]["when"] == {}, f"{name}: final rule must be unconditional")
    return functions


def generators(functions):
    edges = {}
    for name in sorted(functions):
        body = functions[name]
        # The guards observe only zero versus positive; this finite partition is exact.
        remaining = list(product(("zero", "pos"), repeat=len(body["params"])))
        for i, rule in enumerate(body["rules"], 1):
            tests = [(body["params"].index(p), sign) for p, sign in rule["when"].items()]
            matching = [state for state in remaining if all(state[k] == sign for k, sign in tests)]
            if not matching:
                continue
            claimed = set(matching)
            remaining = [state for state in remaining if state not in claimed]
            if "call" not in rule:
                continue
            rows = [["."] * len(rule["args"]) for _ in body["params"]]
            for j, expr in enumerate(rule["args"]):
                if type(expr) is int and expr == 0:
                    for old, name_of_param in enumerate(body["params"]):
                        rows[old][j] = "<" if rule["when"].get(name_of_param) == "pos" else "="
                elif isinstance(expr, str):
                    rows[body["params"].index(expr)][j] = "="
                elif isinstance(expr, dict) and "pred" in expr:
                    rows[body["params"].index(expr["pred"])][j] = "<"
            edges[f"{name}#{i}"] = Graph(name, rule["call"], tuple("".join(r) for r in rows))
    return edges


def simulate(functions, name, args, choices, limit):
    require(name in functions, "unknown entry")
    require(isinstance(args, list) and len(args) == len(functions[name]["params"])
            and all(map(natural, args)), "invalid entry arguments")
    require(isinstance(choices, list) and all(map(natural, choices)), "invalid choices")
    require(0 <= limit <= 10000, "steps must be in 0..10000")
    used = 0
    trace = []
    result = {"entry":name, "input":args, "choices":choices, "step_limit":limit, "trace":trace}
    for _ in range(limit):
        env = dict(zip(functions[name]["params"], args))
        for i, rule in enumerate(functions[name]["rules"], 1):
            if all((env[p] > 0) == (guard == "pos") for p,guard in rule["when"].items()):
                break
        exprs = rule.get("args", [rule.get("return")])
        values = []
        action = {"function":name, "args":args, "rule":f"{name}#{i}"}
        trace.append(action)
        for index, expr in enumerate(exprs):
            if isinstance(expr, dict) and "any" in expr:
                if used == len(choices):
                    return dict(result, status="choice-required", expression_index=index,
                                choices_consumed=used)
                value = choices[used]
                used += 1
            elif isinstance(expr, dict):
                value = env[expr["pred"]] - 1
            elif isinstance(expr, str):
                value = env[expr]
            else:
                value = expr
            values.append(value)
        if "return" in rule:
            return dict(result, status="returned", value=values[0], choices_consumed=used)
        name, args = rule["call"], values
    return dict(result, status="step-limit", next_function=name, next_args=args,
                choices_consumed=used)
