"""Request-tree semantics with an explicit work list. No VM/parser imports."""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Request:
    operation: str
    payload: int
    source: str
    then: Callable


@dataclass(frozen=True)
class Call:
    """Delay a host function until the driver is ready to evaluate it."""
    function: Callable
    args: tuple


@dataclass(frozen=True)
class After:
    """Run a host function after its input computation has produced a tree."""
    computation: object
    function: Callable


class ReferenceLimit(Exception):
    """The reference computation did not produce a result within its budget."""


def drive(current, limit):
    waiting = []
    for _ in range(limit):
        if isinstance(current, After):
            waiting.append(current.function)
            current = current.computation
        elif isinstance(current, Call):
            current = current.function(*current.args)
        elif waiting:
            current = waiting.pop()(current)
        else:
            return current
    raise ReferenceLimit(f"request-tree work limit {limit} reached")


def bind(tree, following):
    """Sequence a language computation after every eventual value of the tree."""
    if isinstance(tree, Request):
        def next_tree(value):
            return After(Call(tree.then, (value,)), lambda t: bind(t, following))
        return Request(tree.operation, tree.payload, tree.source, next_tree)
    return Call(following, (tree,))


class EvalFault(Exception):
    def __init__(self, kind, source):
        self.kind = kind
        self.source = source


DEFAULT_WORK_LIMIT = 2_000_000


def interpret(program, work_limit=DEFAULT_WORK_LIMIT):
    history = []
    captures = calls = 0

    def evaluate(node, env, here):
        if type(node) is int:
            return node

        def get(symbol):
            if symbol not in env:
                raise EvalFault("unbound", here)
            return env[symbol]

        def sequence(child, suffix, following):
            subterm = Call(evaluate, (child, env, here+suffix))
            return After(subterm, lambda tree: bind(tree, following))

        if "var" in node:
            x = get(node["var"])
            if callable(x):
                raise EvalFault("type", here)
            return x
        if "add" in node:
            a, b = node["add"]
            return sequence(a, "/add/0", lambda x:
                            sequence(b, "/add/1", lambda y: x+y))
        if "let" in node:
            s, a, b = node["let"]
            return sequence(a, "/let/1",
                            lambda x: Call(evaluate, (b, {**env,s:x}, here+"/let/2")))
        if "perform" in node:
            op, arg = node["perform"]
            return sequence(arg, "/perform/1", lambda x: Request(op, x, here, lambda v: v))
        if "resume" in node:
            symbol, arg = node["resume"]
            continuation = get(symbol)
            if not callable(continuation):
                raise EvalFault("type", here)
            return sequence(arg, "/resume/1", lambda x: continuation(x, here))

        def fold(tree):
            nonlocal captures
            if not isinstance(tree, Request):
                s, ret = node["return"]
                return Call(evaluate, (ret, {**env,s:tree}, here+"/return/1"))

            def restored(value):
                return After(Call(tree.then, (value,)), fold)

            op = tree.operation
            if op not in node["ops"]:
                return Request(op, tree.payload, tree.source, restored)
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

                return After(restored(value), lambda t: bind(t, reply))

            s, k, clause = node["ops"][op]
            return Call(evaluate, (clause, {**env, s:tree.payload, k:continuation}, here+"/ops/"+op+"/2"))

        return After(Call(evaluate, (node["handle"], env, here+"/handle")), fold)

    try:
        output = drive(Call(evaluate, (program, {}, "")), work_limit)
        if isinstance(output, Request):
            raise EvalFault("unhandled", output.source)
        return ("value", output), history
    except EvalFault as fault:
        return ("error", fault.kind, fault.source), history
