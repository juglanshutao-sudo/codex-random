"""Resumption Room: an offline CBV machine for integer algebraic effects."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path


class Fault(Exception):
    def __init__(self, kind, path, message):
        self.detail = dict(kind=kind, path=path, message=message)
        super().__init__(message)


@dataclass(frozen=True)
class Expr:
    tag: str
    path: str
    args: tuple


def name(x, path):
    if not isinstance(x, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", x):
        raise Fault("syntax", path, "expected an identifier, e.g. pick")
    return x


def parts(x, n, path):
    if not isinstance(x, list) or len(x) != n:
        raise Fault("syntax", path, f"expected an array with {n} fields")
    return x


def parse(x, p="", depth=0):
    if depth > 128:
        raise Fault("syntax", p, "expression depth exceeds 128")
    def child(y, suffix):
        return parse(y, p + suffix, depth + 1)
    if type(x) is int:
        if x.bit_length() > 4096:
            raise Fault("integer_limit", p, "integer exceeds 4096 bits")
        return Expr("int", p, (x,))
    if not isinstance(x, dict):
        raise Fault("syntax", p, "expected integer or expression object")
    if set(x) == {"handle", "return", "ops"}:
        binder, ret = parts(x["return"], 2, p + "/return")
        name(binder, p + "/return/0")
        if not isinstance(x["ops"], dict):
            raise Fault("syntax", p + "/ops", "expected operation table")
        clauses = {}
        for op, spec in x["ops"].items():
            q = "/ops/" + op.replace("~", "~0").replace("/", "~1")
            name(op, p + q)
            arg, k, body = parts(spec, 3, p + q)
            name(arg, p + q + "/0")
            name(k, p + q + "/1")
            if arg == k:
                raise Fault("syntax", p + q + "/1", "payload and resumption binders coincide")
            clauses[op] = (arg, k, child(body, q + "/2"))
        return Expr("handle", p, (child(x["handle"], "/handle"), binder,
                                  child(ret, "/return/1"), clauses))
    if len(x) != 1:
        raise Fault("syntax", p, "expected one expression tag or handle/return/ops")
    tag, value = next(iter(x.items()))
    q = "/" + tag
    if tag == "var":
        return Expr(tag, p, (name(value, p+q),))
    if tag == "add":
        a, b = parts(value, 2, p+q)
        return Expr(tag, p, (child(a, q+"/0"), child(b, q+"/1")))
    if tag == "let":
        s, a, b = parts(value, 3, p+q)
        return Expr(tag, p, (name(s, p+q+"/0"), child(a, q+"/1"), child(b, q+"/2")))
    if tag in ("perform", "resume"):
        s, a = parts(value, 2, p+q)
        return Expr(tag, p, (name(s, p+q+"/0"), child(a, q+"/1")))
    raise Fault("syntax", p, f"unknown or incomplete expression {tag!r}")


@dataclass(frozen=True)
class Frame:
    tag: str
    path: str
    args: tuple


@dataclass(frozen=True)
class Captured:
    number: int
    handler: str
    segment: tuple


def lookup(env, key, path):
    if key not in env:
        raise Fault("unbound", path, f"unbound name {key}")
    return env[key]


def execute(tree, budget=20000):
    events = []
    steps = captures = calls = 0
    try:
        expr = parse(tree)
        env, stack = {}, []
        value = None
        while expr is not None or stack:
            location = expr.path if expr is not None else stack[-1].path
            if steps >= budget:
                raise Fault("budget", location, f"exhausted {budget} machine transitions")
            steps += 1
            if expr is not None:
                tag, p, a = expr.tag, expr.path, expr.args
                expr = None
                if tag == "int":
                    value = a[0]
                elif tag == "var":
                    value = lookup(env, a[0], p)
                    if isinstance(value, Captured):
                        raise Fault("type", p, "a resumption is only usable with resume")
                elif tag == "add":
                    stack.append(Frame("add-right", p, (a[1], env)))
                    expr = a[0]
                elif tag == "let":
                    stack.append(Frame("bind", p, (a[0], a[2], env)))
                    expr = a[1]
                elif tag == "handle":
                    stack.append(Frame("handler", p, (*a[1:], env)))
                    expr = a[0]
                elif tag == "perform":
                    stack.append(Frame("dispatch", p, (a[0],)))
                    expr = a[1]
                elif tag == "resume":
                    k = lookup(env, a[0], p)
                    if not isinstance(k, Captured):
                        raise Fault("type", p, f"{a[0]} is not a resumption")
                    stack.append(Frame("invoke", p, (k,)))
                    expr = a[1]
                continue

            frame = stack.pop()
            tag, p, a = frame.tag, frame.path, frame.args
            if tag == "add-right":
                stack.append(Frame("sum", p, (value,)))
                expr, env = a
            elif tag == "sum":
                value += a[0]
                if value.bit_length() > 4096:
                    raise Fault("integer_limit", p, "sum exceeds 4096 bits")
            elif tag == "bind":
                binder, expr, saved = a
                env = {**saved, binder: value}
            elif tag == "handler":
                binder, expr, _, saved = a
                env = {**saved, binder: value}
            elif tag == "dispatch":
                op = a[0]
                for i in range(len(stack)-1, -1, -1):
                    boundary = stack[i]
                    if boundary.tag == "handler" and op in boundary.args[2]:
                        break
                else:
                    raise Fault("unhandled", p, f"no handler for {op}")
                segment = tuple(stack[i:])
                del stack[i:]
                captures += 1
                k = Captured(captures, boundary.path, segment)
                param, symbol, expr = boundary.args[2][op]
                env = {**boundary.args[3], param: value, symbol: k}
                events.append(dict(event="capture", source=p, handler=k.handler,
                                   capture=k.number, op=op, value=value,
                                   frames=[dict(tag=f.tag, source=f.path) for f in reversed(segment)]))
            elif tag == "invoke":
                k, = a
                calls += 1
                events.append(dict(event="resume", source=p, handler=k.handler,
                                   capture=k.number, call=calls, value=value))
                stack.append(Frame("reply", p, (k.number, k.handler, calls)))
                stack.extend(k.segment)
            elif tag == "reply":
                number, handler, call = a
                events.append(dict(event="reply", source=p, handler=handler,
                                   capture=number, call=call, value=value,
                                   enclosing_calls=[f.args[2] for f in stack if f.tag == "reply"]))
        return dict(ok=True, value=value, steps=steps, events=events)
    except Fault as fault:
        return dict(ok=False, error=fault.detail, steps=steps, events=events)


def human(result):
    def loc(path):
        return path or "<root>"
    for event in result["events"]:
        who = f'k{event["capture"]}'
        if "call" in event:
            who += f'.{event["call"]}'
        print(f'{event["event"]:7} {who} {event.get("op", "")} {event["value"]}'
              f'  at {loc(event["source"])}  handler {loc(event["handler"])}')
        if event.get("enclosing_calls"):
            print("        returns inside call " + " → ".join(map(str, event["enclosing_calls"])))
        if "frames" in event:
            print("        next → " + " → ".join(f'{f["tag"]}@{loc(f["source"])}' for f in event["frames"]))
    if result["ok"]:
        print(f'result  {result["value"]}   ({result["steps"]} transitions)')
    else:
        e = result["error"]
        print(f'error   {e["kind"]} at {loc(e["path"])}: {e["message"]}')


def read_object(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON member {k!r}")
        out[k] = v
    return out


MAX_SOURCE_BYTES = 1024 * 1024


def read_program(stream):
    data = stream.read(MAX_SOURCE_BYTES + 1)
    if len(data) > MAX_SOURCE_BYTES:
        raise ValueError("input exceeds 1 MiB")

    def reject_constant(token):
        raise ValueError(f"invalid JSON number {token!r}")

    return json.loads(data, object_pairs_hook=read_object, parse_constant=reject_constant)


def load_program(filename):
    if str(filename) == "-":
        return read_program(sys.stdin.buffer)
    with Path(filename).open("rb") as stream:
        return read_program(stream)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", help="expression JSON file, or - for stdin")
    cli.add_argument("--json", action="store_true", help="emit a machine-readable trace")
    cli.add_argument("--steps", type=int, default=20000, help="transition budget (default 20000)")
    args = cli.parse_args()
    if args.steps < 1:
        cli.error("--steps must be positive")
    try:
        result = execute(load_program(args.file), args.steps)
    except (OSError, ValueError, RecursionError) as exc:
        result = dict(ok=False, error=dict(kind="input", path="", message=str(exc)),
                      steps=0, events=[])
    if args.json:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        human(result)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
