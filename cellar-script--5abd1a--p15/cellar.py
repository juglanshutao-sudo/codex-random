#!/usr/bin/env python3
"""CellarScript assembler and reversible byte-stack machine."""
import argparse
from dataclasses import dataclass, replace
import json
from pathlib import Path
import re
import sys

MAX_STACK = 256
MAX_CODE = 8192
MAX_STORED_CODE = 65536
MAX_SOURCE = 262144
MAX_REPEAT = 4096

# inverse mnemonic, required depth, change in depth
WORDS = {
    "swap": ("swap", 2, 0), "rot": ("unrot", 3, 0), "unrot": ("rot", 3, 0),
    "add": ("sub", 2, 0), "sub": ("add", 2, 0), "mix": ("mix", 2, 0),
    "plus": ("minus", 1, 0), "minus": ("plus", 1, 0),
    "rol": ("ror", 1, 0), "ror": ("rol", 1, 0),
    "push": ("pop", 0, 1), "pop": ("push", 1, -1),
}
IMMEDIATE = {"push", "pop", "plus", "minus"}
RESERVED = set(WORDS) | {"def", "run", "end", "call", "undo", "repeat"}


class LanguageError(ValueError):
    def __init__(self, message, **context):
        super().__init__(message)
        self.context = context


@dataclass(frozen=True, slots=True)
class Site:
    block: str
    line: int
    operation: str
    iteration: int | None = None

    def record(self):
        row = {"block": self.block, "line": self.line, "op": self.operation}
        if self.iteration is not None:
            row["iteration"] = self.iteration
        return row


@dataclass(frozen=True, slots=True)
class Trail:
    site: Site
    inner: "Trail | None"
    length: int


@dataclass(frozen=True)
class Op:
    name: str
    arg: int | None
    line: int
    block: str

    trail: Trail | None = None

    def at(self, site):
        return replace(self, trail=Trail(site, self.trail, 1 + (self.trail.length if self.trail else 0)))

    def context(self):
        rows = []
        trail = self.trail
        while trail and len(rows) < 32:
            rows.append(trail.site.record())
            trail = trail.inner
        if trail:
            rows.append({"omitted_frames": trail.length})
        return rows

    def spelling(self):
        return self.name if self.arg is None else f"{self.name} {self.arg}"


def inverse(code):
    return [replace(op, name=WORDS[op.name][0]) for op in reversed(code)]


def number(token, largest, where):
    if not re.fullmatch(r"[0-9]{1,5}", token) or int(token) > largest:
        raise LanguageError(f"{where}: expected decimal integer 0..{largest}, got {token!r}")
    return int(token)


def compile_source(source):
    if len(source.encode("utf-8")) > MAX_SOURCE:
        raise LanguageError(f"source exceeds {MAX_SOURCE} UTF-8 bytes")
    definitions = {}
    main = None
    frames = []
    block = ""
    stored = 0

    for line_no, raw in enumerate(source.splitlines(), 1):
        words = raw.partition("#")[0].split()
        if not words:
            continue
        where = f"line {line_no}"
        name, *args = words
        if not frames:
            if main is not None:
                raise LanguageError(f"{where}: run is the final block")
            if name == "def" and len(args) == 1:
                block = args[0]
                if not re.fullmatch(r"[a-z][a-z0-9_]*", block) or block in RESERVED:
                    raise LanguageError(f"{where}: invalid or reserved block name {block!r}")
                if block in definitions:
                    raise LanguageError(f"{where}: duplicate definition {block!r}")
            elif words == ["run"]:
                block = "run"
            else:
                raise LanguageError(f"{where}: expected 'def name' or 'run'")
            frames.append((line_no, 1, []))
            continue

        body = frames[-1][2]
        if name == "end" and not args:
            opening, times, done = frames.pop()
            if frames:
                outer = frames[-1][2]
                if len(outer) + len(done) * times > MAX_CODE:
                    raise LanguageError(f"line {opening}: repeat exceeds {MAX_CODE} instructions")
                if done:
                    for iteration in range(1, times + 1):
                        site = Site(block, opening, f"repeat {times}", iteration)
                        outer.extend(op.at(site) for op in done)
            elif block == "run":
                main = done
            else:
                stored += len(done)
                if stored > MAX_STORED_CODE:
                    raise LanguageError(f"{where}: definitions exceed {MAX_STORED_CODE} instructions")
                definitions[block] = done
        elif name == "repeat" and len(args) == 1:
            times = number(args[0], MAX_REPEAT, where)
            if len(frames) >= 32:
                raise LanguageError(f"{where}: repeat nesting exceeds 31")
            frames.append((line_no, times, []))
        elif name in {"call", "undo"} and len(args) == 1:
            target = args[0]
            if target not in definitions:
                raise LanguageError(f"{where}: {target!r} must be defined before this block")
            called = definitions[target]
            if len(body) + len(called) > MAX_CODE:
                raise LanguageError(f"{where}: expanded block exceeds {MAX_CODE} instructions")
            site = Site(block, line_no, f"{name} {target}")
            ordered = called if name == "call" else inverse(called)
            body.extend(op.at(site) for op in ordered)
        elif name in WORDS and len(args) == int(name in IMMEDIATE):
            arg = number(args[0], 255, where) if args else None
            body.append(Op(name, arg, line_no, block))
            if len(body) > MAX_CODE:
                raise LanguageError(f"{where}: expanded block exceeds {MAX_CODE} instructions")
        else:
            if name in IMMEDIATE:
                expected = f"'{name} BYTE'"
            elif name in WORDS or name == "end":
                expected = f"'{name}' with no argument"
            elif name in {"call", "undo", "repeat"}:
                expected = f"'{name}' with one argument"
            else:
                raise LanguageError(f"{where}: unknown instruction {name!r}")
            raise LanguageError(f"{where}: expected {expected}")
    if frames:
        raise LanguageError(f"line {frames[-1][0]}: block is missing 'end'")
    if main is None:
        raise LanguageError("missing final 'run' block")
    return main


def stack_effect(code):
    """Exact interval for input *height* alone, independent of word values."""
    delta = 0
    minimum = 0
    peak = 0
    guards = 0
    for op in code:
        _, needed, change = WORDS[op.name]
        minimum = max(minimum, needed - delta)
        delta += change
        peak = max(peak, delta)
        guards += op.name == "pop"
    upper = MAX_STACK - peak
    domain = [minimum, upper] if minimum <= upper else None
    return {"input_height": domain, "net_change": delta, "peak_above_input": peak,
            "literal_guards": guards}


def read_stack(text):
    try:
        values = json.loads(text)
    except (ValueError, RecursionError) as err:
        raise LanguageError("stack must be a JSON array of bytes, for example [1,2]") from err
    if type(values) is not list or len(values) > MAX_STACK:
        raise LanguageError(f"stack must be a JSON array with at most {MAX_STACK} bytes")
    for i, value in enumerate(values):
        if type(value) is not int or not 0 <= value <= 255:
            raise LanguageError(f"stack[{i}] must be an integer 0..255")
    return values


def step_error(direction, step, op, reason):
    context = op.context()
    msg = f"{direction} step {step}, {op.block} line {op.line} ({op.spelling()}): {reason}"
    if context:
        chain = []
        for row in context:
            if "omitted_frames" in row:
                chain.append(f"{row['omitted_frames']} inner frames omitted")
            else:
                label = f"{row['block']} line {row['line']} {row['op']}"
                if "iteration" in row:
                    label += f" iteration {row['iteration']}"
                chain.append(label)
        msg += " via " + " > ".join(chain)
    return LanguageError(msg, direction=direction, step=step, line=op.line,
                         block=op.block, op=op.spelling(), context=context)


def execute(code, initial, direction, trace=None):
    stack = initial.copy()
    for step, op in enumerate(code, 1):
        name = op.name
        _, required, _ = WORDS[name]
        if len(stack) < required:
            raise step_error(direction, step, op, f"needs {required} stack cells, has {len(stack)}")
        if name == "push":
            if len(stack) == MAX_STACK:
                raise step_error(direction, step, op, f"stack capacity {MAX_STACK} exceeded")
            stack.append(op.arg)
        elif name == "pop":
            if stack[-1] != op.arg:
                raise step_error(direction, step, op, f"expected top {op.arg}, found {stack[-1]}")
            stack.pop()
        elif name == "swap":
            stack[-2], stack[-1] = stack[-1], stack[-2]
        elif name == "rot":
            stack[-3:] = [stack[-2], stack[-1], stack[-3]]
        elif name == "unrot":
            stack[-3:] = [stack[-1], stack[-3], stack[-2]]
        elif name == "add":
            stack[-1] = (stack[-1] + stack[-2]) % 256
        elif name == "sub":
            stack[-1] = (stack[-1] - stack[-2]) % 256
        elif name == "mix":
            stack[-1] ^= stack[-2]
        elif name == "plus":
            stack[-1] = (stack[-1] + op.arg) % 256
        elif name == "minus":
            stack[-1] = (stack[-1] - op.arg) % 256
        elif name == "rol":
            stack[-1] = ((stack[-1] << 1) & 255) | (stack[-1] >> 7)
        elif name == "ror":
            stack[-1] = (stack[-1] >> 1) | ((stack[-1] & 1) << 7)
        if trace:
            trace({"direction": direction, "step": step, "block": op.block,
                   "line": op.line, "op": op.spelling(), "context": op.context(), "stack": stack.copy()})
    return stack


def load_source(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_SOURCE + 1)
    if len(data) > MAX_SOURCE:
        raise LanguageError(f"source exceeds {MAX_SOURCE} UTF-8 bytes")
    return data.decode("utf-8")


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("run", "back", "roundtrip", "invert", "check"):
        p = sub.add_parser(command)
        p.add_argument("file", type=Path)
        if command not in {"invert", "check"}:
            p.add_argument("stack", help="JSON byte stack, top at right")
            p.add_argument("--trace", action="store_true", help="write one JSON step per line to stderr")
    args = parser.parse_args()
    try:
        code = compile_source(load_source(args.file))
        if args.command == "check":
            print(json.dumps({"steps": len(code), "forward": stack_effect(code),
                              "inverse": stack_effect(inverse(code))}, indent=2))
            return 0
        if args.command == "invert":
            print("run")
            for op in inverse(code):
                print("  " + op.spelling())
            print("end")
            return 0
        stack = read_stack(args.stack)
        trace = (lambda row: print(json.dumps(row), file=sys.stderr)) if args.trace else None
        if args.command == "back":
            result = execute(inverse(code), stack, "back", trace)
        else:
            result = execute(code, stack, "run", trace)
        if args.command == "roundtrip":
            recovered = execute(inverse(code), result, "back", trace)
            if recovered != stack:
                raise LanguageError("inverse failed to recover the input")
            print(json.dumps({"input": stack, "output": result, "recovered": recovered}))
        else:
            print(json.dumps(result))
        return 0
    except (LanguageError, UnicodeError, OSError) as err:
        if getattr(args, "trace", False):
            message = {"error": str(err), **getattr(err, "context", {})}
            print(json.dumps(message), file=sys.stderr)
        else:
            print(f"cellar: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(cli())
