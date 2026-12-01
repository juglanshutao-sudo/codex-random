"""Parser, bounded call interpreter and device display list."""
from dataclasses import dataclass
import hashlib
import json
import re

from affine import IDENTITY, bounded, concat, device_probe, point, transform

SCHEMA = "turtle-stack/trace-1"
MAX_SOURCE = 262144
MAX_STEPS = 12000
MAX_DEPTH = 64
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,63}\Z")
COLOR = re.compile(r"none|#[0-9a-fA-F]{6}\Z")
REAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
ARITY = {"canvas":2, "path":4, "end":0, "push":0, "pop":0, "use":1,
         "translate":2, "scale":2, "rotate":1, "matrix":6,
         "M":2, "L":2, "Q":4, "C":6, "Z":0}
TRANSFORMS = {"translate", "scale", "rotate", "matrix"}
SEGMENTS = {"M", "L", "Q", "C", "Z"}


class ProgramError(ValueError):
    pass


@dataclass(frozen=True)
class Instruction:
    line: int
    op: str
    args: tuple


def number(token):
    if not REAL.fullmatch(token):
        raise ValueError(f"expected a decimal number, got {token!r}")
    return bounded(float(token))


def parse(source):
    if len(source.encode("utf-8")) > MAX_SOURCE:
        raise ProgramError(f"source exceeds {MAX_SOURCE} bytes")
    main, definitions = [], {}
    current, definition_line = main, None
    for line, raw in enumerate(source.splitlines(), 1):
        fields = raw.split("//", 1)[0].split()
        if not fields:
            continue
        op, *args = fields
        try:
            if op == "def":
                if current is not main or len(args) != 1 or not IDENT.fullmatch(args[0]):
                    raise ValueError("expected top-level def NAME")
                if args[0] in definitions:
                    raise ValueError("duplicate definition")
                current = definitions[args[0]] = []
                definition_line = line
                continue
            if op == "done":
                if current is main or args:
                    raise ValueError("unexpected done")
                current = main
                continue
            if op not in ARITY:
                raise ValueError(f"unknown instruction {op!r}")
            if len(args) != ARITY[op]:
                raise ValueError(f"{op} expects {ARITY[op]} operands")
            if op == "path":
                name, fill, stroke, width = args
                if not IDENT.fullmatch(name) or not all(COLOR.fullmatch(c) for c in (fill, stroke)):
                    raise ValueError("expected path NAME FILL STROKE WIDTH (none or #rrggbb)")
                args = [name, fill, stroke, number(width)]
                if args[-1] < 0:
                    raise ValueError("negative stroke width")
            elif op == "use":
                if not IDENT.fullmatch(args[0]):
                    raise ValueError("invalid symbol name")
            else:
                args = list(map(number, args))
            current.append(Instruction(line, op, tuple(args)))
        except ValueError as exc:
            raise ProgramError(f"line {line}: {exc}") from exc
    if current is not main:
        raise ProgramError(f"line {definition_line}: missing done")
    if not main or main[0].op != "canvas":
        raise ProgramError("main program must start with canvas WIDTH HEIGHT")
    for block in [main, *definitions.values()]:
        for ins in block:
            if ins.op == "use" and ins.args[0] not in definitions:
                raise ProgramError(f"line {ins.line}: unknown symbol {ins.args[0]}")
    return main, definitions


class Machine:
    def __init__(self, definitions):
        self.definitions = definitions
        self.matrix = IDENTITY
        self.origin = None
        self.saved = []
        self.calls = []
        self.events = []
        self.canvas = None
        self.path = None
        self.has_move = False

    def fail(self, line, message):
        chain = "".join(f" ← {name}@{caller}" for name, caller in reversed(self.calls))
        raise ProgramError(f"line {line}: {message}{chain}")

    def emit(self, ins, op=None, segment=None):
        if len(self.events) >= MAX_STEPS:
            self.fail(ins.line, f"expanded program exceeds {MAX_STEPS} steps")
        self.events.append({
            "step": len(self.events)+1, "line": ins.line, "op": op or ins.op,
            "args": list(ins.args), "ctm": list(self.matrix), "origin": self.origin,
            "depth": len(self.saved), "calls": [line for _, line in self.calls],
            "segment": segment,
        })

    def execute(self, block):
        floor = len(self.saved)
        for ins in block:
            op, args = ins.op, ins.args
            segment = None
            if op in TRANSFORMS:
                try:
                    self.matrix = concat(self.matrix, transform(op, args))
                except ValueError as exc:
                    self.fail(ins.line, str(exc))
                previous = self.origin
                self.origin = len(self.events)+1
                self.emit(ins)
                self.events[-1]["parent"] = previous
                continue
            if op == "canvas":
                if self.canvas is not None or min(args) <= 0:
                    self.fail(ins.line, "canvas must be declared once with positive dimensions")
                self.canvas = args
            elif op == "push":
                if len(self.saved) >= MAX_DEPTH:
                    self.fail(ins.line, "matrix stack depth exceeded")
                self.saved.append((self.matrix, self.origin, ins.line))
            elif op == "pop":
                if len(self.saved) == floor:
                    self.fail(ins.line, "pop has no matching push in this scope")
                self.matrix, self.origin, _ = self.saved.pop()
            elif op == "use":
                if any(name == args[0] for name, _ in self.calls):
                    self.fail(ins.line, f"recursive use {args[0]}")
                if len(self.calls) >= MAX_DEPTH:
                    self.fail(ins.line, "symbol call depth exceeded")
                saved = self.matrix, self.origin
                self.calls.append((args[0], ins.line))
                self.emit(ins)
                self.execute(self.definitions[args[0]])
                self.calls.pop()
                self.matrix, self.origin = saved
                self.emit(ins, "return")
                continue
            elif op == "path":
                if self.path is not None:
                    self.fail(ins.line, "end the current path before opening another")
                self.path, self.has_move = ins.line, False
            elif op == "end":
                if self.path is None:
                    self.fail(ins.line, "end outside a path")
                if not self.has_move:
                    self.fail(ins.line, "empty path")
                self.path = None
            elif op in SEGMENTS:
                if self.path is None or (op != "M" and not self.has_move):
                    self.fail(ins.line, f"{op} requires an open path starting with M")
                self.has_move = True
                try:
                    coords = [point(self.matrix, *args[i:i+2]) for i in range(0, len(args), 2)]
                except ValueError as exc:
                    self.fail(ins.line, str(exc))
                segment = [op, *coords]
            self.emit(ins, segment=segment)
        if len(self.saved) != floor:
            self.fail(self.saved[-1][2], "push has no matching pop in this scope")


def compile_source(source):
    main, definitions = parse(source)
    vm = Machine(definitions)
    vm.execute(main)
    if vm.path is not None:
        vm.fail(vm.path, "path has no matching end")
    return {"schema":SCHEMA, "source":source, "sha256":hashlib.sha256(source.encode()).hexdigest(),
            "events":vm.events}


def canonical(value):
    return json.dumps(value, allow_nan=False, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def verified_trace(raw):
    doc = json.loads(raw)
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or not isinstance(doc.get("source"), str):
        raise ProgramError("unsupported trace schema or missing source")
    expected = compile_source(doc["source"])
    if canonical(doc) != canonical(expected):
        raise ProgramError("trace differs from re-executed program")
    return expected


def display(events):
    canvas, paths = None, []
    for event in events:
        op, args = event["op"], event["args"]
        if op == "canvas":
            canvas = args
        elif op == "path":
            name, fill, stroke, width = args
            paths.append({"name":name, "fill":fill, "stroke":stroke, "width":width, "segments":[]})
        elif event["segment"] is not None:
            paths[-1]["segments"].append(event["segment"])
    return {"canvas": canvas, "paths": paths}


def explain(events, step, probe=None, device=None):
    event = events[step-1]
    chain = []
    origin = event["origin"]
    while origin is not None:
        entry = events[origin-1]
        chain.append({key:entry[key] for key in ("step", "line", "op", "args", "calls")})
        origin = entry["parent"]
    result = {"event":event, "transforms":list(reversed(chain))}
    if probe is not None:
        result["probe"] = {"local":list(probe), "device":point(event["ctm"], *probe)}
    if device is not None:
        result["device_probe"] = device_probe(event["ctm"], *device)
    return result
