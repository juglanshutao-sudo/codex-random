"""An iterative, call-by-value evaluator with one-shot deep handlers."""
from dataclasses import dataclass, field


def pointer(base, *parts):
    escaped = [str(p).replace("~", "~0").replace("/", "~1") for p in parts]
    return base + "/" + "/".join(escaped)


class Fault(Exception):
    def __init__(self, kind, path, detail):
        self.info = {"kind": kind, "path": path, "detail": detail}


@dataclass
class Frame:
    id: int
    kind: str
    path: str
    data: tuple

    def label(self):
        return {"id": self.id, "kind": self.kind, "path": self.path}


@dataclass
class Handle:
    id: int
    frames: list
    spent: bool = False


@dataclass
class Machine:
    stack: list = field(default_factory=list)
    trace: list = field(default_factory=list)
    next_frame: int = 0
    next_handle: int = 0

    def push(self, kind, path, *data):
        self.next_frame += 1
        self.stack.append(Frame(self.next_frame, kind, path, data))

    def run(self, program, limit=100000):
        expr, env, path = program, {}, ""
        evaluating, value = True, 0
        try:
            for step in range(1, limit + 1):
                if evaluating:
                    tag, arg = next(iter(expr.items()))
                    if tag == "int":
                        value, evaluating = arg, False
                    elif tag == "var":
                        if ("value", arg) not in env:
                            raise Fault("unbound-variable", path, arg)
                        value, evaluating = env["value", arg], False
                    elif tag == "let":
                        name, first, body = arg
                        self.push("let", path, env, name, body)
                        expr, path = first, pointer(path, tag, 1)
                    elif tag == "add":
                        self.push("add-left", path, env, arg[1])
                        expr, path = arg[0], pointer(path, tag, 0)
                    elif tag in ("perform", "resume"):
                        self.push(tag, path, env, arg[0])
                        expr, path = arg[1], pointer(path, tag, 1)
                    elif tag == "handle":
                        self.push("handler", path, env, arg)
                        expr, path = arg["body"], pointer(path, tag, "body")
                    else:
                        raise Fault("unknown-tag", path, tag)
                    continue

                if not self.stack:
                    return {"value": value, "trace": self.trace, "steps": step}
                frame = self.stack.pop()
                kind, path, args = frame.kind, frame.path, frame.data
                evaluating = True
                if kind == "let":
                    outer, name, expr = args
                    env, path = {**outer, ("value", name): value}, pointer(path, "let", 2)
                elif kind == "add-left":
                    env, expr = args
                    self.push("add-right", path, value)
                    path = pointer(path, "add", 1)
                elif kind == "add-right":
                    value, evaluating = args[0] + value, False
                elif kind == "handler":
                    outer, spec = args
                    name, expr = spec["return"]
                    self.trace.append({"event": "return", "handler": frame.id, "path": path, "value": value})
                    env, path = {**outer, ("value", name): value}, pointer(path, "handle", "return", 1)
                elif kind == "perform":
                    _, op = args
                    match = next((i for i in range(len(self.stack)-1, -1, -1)
                                  if self.stack[i].kind == "handler" and
                                  op in self.stack[i].data[1]["ops"]), None)
                    if match is None:
                        self.trace.append({"event": "perform", "op": op, "path": path,
                                           "arg": value, "handler": None, "stack": [f.label() for f in self.stack]})
                        raise Fault("unhandled-effect", path, op)
                    # The delimiter itself belongs to the continuation. Unmatched
                    # inner handlers travel in the suffix and become active again.
                    captured = self.stack[match:]
                    del self.stack[match:]
                    delimiter = captured[0]
                    outer, spec = delimiter.data
                    param, name, expr = spec["ops"][op]
                    self.next_handle += 1
                    handle = Handle(self.next_handle, captured)
                    self.trace.append({"event": "perform", "op": op, "path": path, "arg": value,
                                       "handler": delimiter.id, "handle": handle.id,
                                       "captured": [f.label() for f in captured]})
                    env = {**outer, ("value", param): value, ("handle", name): handle}
                    path = pointer(delimiter.path, "handle", "ops", op, 2)
                elif kind == "resume":
                    outer, name = args
                    handle = outer.get(("handle", name))
                    if handle is None:
                        raise Fault("unbound-handle", path, name)
                    if handle.spent:
                        raise Fault("used-handle", path, name)
                    handle.spent = True
                    self.trace.append({"event": "resume", "path": path, "value": value, "handle": handle.id,
                                       "restored": [f.id for f in handle.frames]})
                    self.push("resume-result", path, handle.id)
                    self.stack.extend(handle.frames)
                    evaluating = False
                elif kind == "resume-result":
                    self.trace.append({"event": "resume-return", "path": path, "value": value, "handle": args[0]})
                    evaluating = False
            raise Fault("step-limit", path, str(limit))
        except Fault as error:
            return {"error": error.info, "trace": self.trace, "steps": step}
