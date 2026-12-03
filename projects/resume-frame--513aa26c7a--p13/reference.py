"""Direct semantics. A computation is a value or a suspended operation with a closure.

This executable oracle has neither a stack of machine frames nor frame identifiers.
It is used only on shallow test terms (Python recursion bounds its host closures).
"""
from dataclasses import dataclass


class Problem(Exception):
    def __init__(self, kind, path):
        self.kind, self.path = kind, path


@dataclass
class Request:
    op: str
    arg: int
    path: str
    tail: object


def bind(term, then):
    if isinstance(term, int):
        return then(term)
    return Request(term.op, term.arg, term.path, lambda v: bind(term.tail(v), then))


def child(path, *indices):
    return path + "".join("/" + str(i).replace("~", "~0").replace("/", "~1") for i in indices)


def interpret(term, values, handles, path):
    tag, slots = next(iter(term.items()))
    if tag == "int":
        return slots
    if tag == "var":
        if slots not in values:
            raise Problem("unbound-variable", path)
        return values[slots]
    if tag == "let":
        name, initial, body = slots
        return bind(interpret(initial, values, handles, child(path, tag, 1)),
                    lambda n: interpret(body, dict(values, **{name: n}), handles, child(path, tag, 2)))
    if tag == "add":
        left, right = slots
        return bind(interpret(left, values, handles, child(path, tag, 0)),
                    lambda x: bind(interpret(right, values, handles, child(path, tag, 1)), lambda y: x + y))
    if tag == "perform":
        op, arg = slots
        return bind(interpret(arg, values, handles, child(path, tag, 1)),
                    lambda n: Request(op, n, path, lambda answer: answer))
    if tag == "resume":
        name, arg = slots
        def resume(n):
            if name not in handles:
                raise Problem("unbound-handle", path)
            return handles[name](n, path)
        return bind(interpret(arg, values, handles, child(path, tag, 1)), resume)

    def handle(result):
        if isinstance(result, int):
            param, body = slots["return"]
            return interpret(body, dict(values, **{param: result}), handles, child(path, tag, "return", 1))
        if result.op not in slots["ops"]:
            return Request(result.op, result.arg, result.path, lambda n: handle(result.tail(n)))
        param, name, body = slots["ops"][result.op]
        used = False
        def continuation(answer, origin):
            nonlocal used
            if used:
                raise Problem("used-handle", origin)
            used = True
            return handle(result.tail(answer))
        return interpret(body, dict(values, **{param: result.arg}), dict(handles, **{name: continuation}),
                         child(path, tag, "ops", result.op, 2))

    return handle(interpret(slots["body"], values, handles, child(path, tag, "body")))


def outcome(program):
    try:
        result = interpret(program, {}, {}, "")
        if isinstance(result, int):
            return {"value": result}
        raise Problem("unhandled-effect", result.path)
    except Problem as issue:
        return {"kind": issue.kind, "path": issue.path}
