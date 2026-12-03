"""Denotational oracle for small, well-formed programs. No VM/parser imports."""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Request:
    operation: str
    payload: int
    source: str
    then: Callable


def bind(tree, following):
    """Sequence one computation after every eventual value of another."""
    if isinstance(tree, Request):
        return Request(tree.operation, tree.payload, tree.source,
                       lambda v: bind(tree.then(v), following))
    return following(tree)


class EvalFault(Exception):
    def __init__(self, kind, source):
        self.kind = kind
        self.source = source


def interpret(program):
    history = []
    captures = calls = 0

    def evaluate(node, env, here):
        if type(node) is int:
            return node

        def get(symbol):
            if symbol not in env:
                raise EvalFault("unbound", here)
            return env[symbol]

        if "var" in node:
            x = get(node["var"])
            if callable(x):
                raise EvalFault("type", here)
            return x
        if "add" in node:
            a, b = node["add"]
            return bind(evaluate(a, env, here+"/add/0"), lambda x:
                        bind(evaluate(b, env, here+"/add/1"), lambda y: x+y))
        if "let" in node:
            s, a, b = node["let"]
            return bind(evaluate(a, env, here+"/let/1"),
                        lambda x: evaluate(b, {**env,s:x}, here+"/let/2"))
        if "perform" in node:
            op, arg = node["perform"]
            return bind(evaluate(arg, env, here+"/perform/1"),
                        lambda x: Request(op, x, here, lambda value: value))
        if "resume" in node:
            symbol, arg = node["resume"]
            continuation = get(symbol)
            if not callable(continuation):
                raise EvalFault("type", here)
            return bind(evaluate(arg, env, here+"/resume/1"),
                        lambda x: continuation(x, here))

        def fold(tree):
            nonlocal captures
            if not isinstance(tree, Request):
                s, ret = node["return"]
                return evaluate(ret, {**env,s:tree}, here+"/return/1")
            op = tree.operation
            if op not in node["ops"]:
                return Request(op, tree.payload, tree.source, lambda x: fold(tree.then(x)))
            captures += 1
            capture = captures
            history.append(("capture", tree.source, here, capture, None, tree.payload))

            def continuation(value, source):
                nonlocal calls
                calls += 1
                call = calls
                history.append(("resume", source, here, capture, call, value))
                def reply(answer):
                    history.append(("reply", source, here, capture, call, answer))
                    return answer
                return bind(fold(tree.then(value)), reply)

            s, k, clause = node["ops"][op]
            return evaluate(clause, {**env, s:tree.payload, k:continuation}, here+"/ops/"+op+"/2")

        return fold(evaluate(node["handle"], env, here+"/handle"))

    try:
        output = evaluate(program, {}, "")
        if isinstance(output, Request):
            raise EvalFault("unhandled", output.source)
        return ("value", output), history
    except EvalFault as fault:
        return ("error", fault.kind, fault.source), history
