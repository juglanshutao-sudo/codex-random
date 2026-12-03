"""Input grammar and concrete natural-number semantics. No graph algorithms."""
import hashlib
import json
import re
from pathlib import Path

IDENT = re.compile(r"[a-zA-Z_][a-zA-Z_0-9]{0,63}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    def strict_object(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, f"duplicate key {key!r}")
            obj[key] = value
        return obj
    return json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=strict_object)


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def identifier(value):
    return isinstance(value, str) and IDENT.fullmatch(value)


def program(path):
    source = read_json(path)
    require(isinstance(source, dict) and set(source) == {"functions"}, "expected {functions}")
    funcs = source["functions"]
    require(isinstance(funcs, dict) and 1 <= len(funcs) <= 32, "expected 1..32 functions")
    for name, fn in funcs.items():
        require(identifier(name), f"invalid function name {name!r}")
        require(isinstance(fn, dict) and set(fn) == {"params", "body"}, f"{name}: expected params and body")
        ps = fn["params"]
        require(isinstance(ps, list) and len(ps) <= 8 and all(identifier(p) for p in ps)
                and len(set(ps)) == len(ps), f"{name}: expected up to 8 distinct parameters")

    def atom(value, params, positive, site):
        if type(value) is int and value >= 0:
            return
        if isinstance(value, str) and value in params:
            return
        if isinstance(value, dict) and set(value) == {"pred"} and isinstance(value["pred"], str) and value["pred"] in positive:
            return
        raise ValueError(f"{site}: expected natural, parameter, or pred of a known positive parameter")

    def walk(body, ps, positive, tested, site):
        require(isinstance(body, dict), f"{site}: expected a term")
        if set(body) == {"if0", "zero", "positive"}:
            p = body["if0"]
            require(isinstance(p, str) and p in ps and p not in tested, f"{site}: invalid/repeated test")
            walk(body["zero"], ps, positive, tested | {p}, site + ".z")
            walk(body["positive"], ps, positive | {p}, tested | {p}, site + ".p")
        elif set(body) == {"return"}:
            atom(body["return"], ps, positive, site)
        elif set(body) == {"call", "args"}:
            target, args = body["call"], body["args"]
            require(isinstance(target, str) and target in funcs, f"{site}: unknown callee")
            require(isinstance(args, list) and len(args) == len(funcs[target]["params"]), f"{site}: wrong arity")
            for arg in args:
                atom(arg, ps, positive, site)
        else:
            raise ValueError(f"{site}: expected if0, call, or return")
    for name, fn in funcs.items():
        walk(fn["body"], fn["params"], set(), set(), name)
    return source


def evaluate(source, name, args, fuel, trace=False):
    funcs = source["functions"]
    require(name in funcs and len(args) == len(funcs[name]["params"]), "unknown entry or wrong arity")
    require(all(type(a) is int and a >= 0 for a in args) and fuel >= 0, "expected natural inputs and fuel")
    for steps in range(fuel + 1):
        fn = funcs[name]
        env = dict(zip(fn["params"], args))

        def value(expr):
            if type(expr) is int:
                return expr
            return env[expr] if isinstance(expr, str) else env[expr["pred"]] - 1

        if trace:
            print(f"  {steps:3}  {name}({', '.join(map(str, args))})")
        node = fn["body"]
        while "if0" in node:
            node = node["zero" if env[node["if0"]] == 0 else "positive"]
        if "return" in node:
            return {"status": "returned", "value": value(node["return"]), "calls": steps}
        if steps == fuel:
            return {"status": "fuel", "function": name, "args": args, "calls": steps}
        name, args = node["call"], [value(a) for a in node["args"]]
