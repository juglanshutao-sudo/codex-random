"""Strict, line-oriented parser and CFG. No analysis or execution here."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re


NAME = r"[A-Za-z_][A-Za-z0-9_]*"
MAX_SOURCE_BYTES = 1_048_576
MAX_NODES = 2000
MAX_SYMBOLS = 256
MAX_INPUTS = 12


@dataclass(frozen=True)
class Span:
    line: int
    column: int
    length: int

    def as_dict(self):
        return {"line": self.line, "column": self.column, "length": self.length}


class InputError(ValueError):
    def __init__(self, message, filename="<input>", span=None, hint=None):
        self.message, self.filename = message, filename
        self.span = span or Span(1, 1, 1)
        self.hint = hint
        super().__init__(f"{filename}:{self.span.line}:{self.span.column}: {message}")

    def as_dict(self):
        return {"code": "INPUT_ERROR", "message": self.message,
                "file": self.filename, "span": self.span.as_dict(), "hint": self.hint}


@dataclass(frozen=True)
class Instruction:
    id: int
    op: str
    args: tuple[str, ...]
    span: Span
    block: str
    text: str


@dataclass
class Program:
    source: str
    filename: str
    symbols: dict[str, str]
    inputs: tuple[str, ...]
    booleans: dict[str, bool]
    blocks: dict[str, tuple[int, ...]]
    entry: int
    instructions: tuple[Instruction, ...]
    successors: tuple[tuple[int, ...], ...]

    @property
    def sha256(self):
        return hashlib.sha256(self.source.encode("utf-8")).hexdigest()

    @property
    def owners(self):
        return tuple(n for n, k in self.symbols.items() if k == "owner")

    @property
    def references(self):
        return tuple(n for n, k in self.symbols.items() if k == "ref")


PATTERNS = [
    ("new", rf"new\s+({NAME})"),
    ("move", rf"move\s+({NAME})\s*<-\s*({NAME})"),
    ("borrow", rf"borrow\s+({NAME})\s*=\s*&(mut\s+)?({NAME})"),
    ("use", rf"use\s+({NAME})"),
    ("write", rf"write\s+({NAME})"),
    ("drop", rf"drop\s+({NAME})"),
    ("set", rf"set\s+({NAME})\s*=\s*(!?{NAME})"),
    ("branch", rf"branch\s+({NAME})\s*\?\s*({NAME})\s*:\s*({NAME})"),
    ("jump", rf"jump\s+({NAME})"),
    ("return", r"return"),
]
TERMINATORS = {"branch", "jump", "return"}


def parse(source: str, filename: str = "<input>") -> Program:
    if len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise InputError(f"source exceeds {MAX_SOURCE_BYTES} UTF-8 bytes", filename)
    symbols, inputs, booleans = {}, [], {}
    blocks, block_spans, instructions = {}, {}, []
    entry_name, entry_span, current = None, None, None

    def fail(message, span, hint=None):
        raise InputError(message, filename, span, hint)

    def require(name, kinds, span):
        if name not in symbols:
            fail(f"undeclared name '{name}'", span, "Declare owner, ref, input or bool before the first block.")
        if symbols[name] not in kinds:
            fail(f"'{name}' is {symbols[name]}; expected {' or '.join(kinds)}", span)

    for line_no, raw in enumerate(source.splitlines(), 1):
        content = raw.split("#", 1)[0]
        text = content.strip()
        if not text:
            continue
        span = Span(line_no, len(content) - len(content.lstrip()) + 1, len(text))
        label = re.fullmatch(rf"({NAME}):", text)
        if label:
            if current is not None:
                if not blocks[current] or instructions[blocks[current][-1]].op not in TERMINATORS:
                    fail(f"block '{current}' needs branch, jump or return", block_spans[current])
            current = label[1]
            if current in blocks:
                fail(f"duplicate block '{current}'", span)
            blocks[current], block_spans[current] = [], span
            continue
        if current is None:
            decl = re.fullmatch(rf"(owner|ref|input)\s+({NAME})", text)
            boolean = re.fullmatch(rf"bool\s+({NAME})\s*=\s*(true|false)", text)
            entry = re.fullmatch(rf"entry\s+({NAME})", text)
            if decl or boolean:
                kind, name = (decl[1], decl[2]) if decl else ("bool", boolean[1])
                if name in {"true", "false"}:
                    fail(f"'{name}' is a reserved boolean literal", span)
                if name in symbols:
                    fail(f"duplicate symbol '{name}'", span)
                symbols[name] = kind
                if kind == "input":
                    inputs.append(name)
                if kind == "bool":
                    booleans[name] = boolean[2] == "true"
                if len(symbols) > MAX_SYMBOLS or len(inputs) > MAX_INPUTS:
                    fail(f"limit exceeded: {MAX_SYMBOLS} symbols, {MAX_INPUTS} inputs", span)
                continue
            if entry:
                if entry_name is not None:
                    fail("entry may be declared only once", span)
                entry_name, entry_span = entry[1], span
                continue
            fail("expected a declaration or block label", span,
                 "Start with owner x, ref r, input flag, bool again = true, or entry start.")
        if blocks[current] and instructions[blocks[current][-1]].op in TERMINATORS:
            fail(f"instruction after terminator in '{current}'", span,
                 "Start a new named block; there is no implicit fallthrough.")
        op, args = None, ()
        for candidate, pattern in PATTERNS:
            match = re.fullmatch(pattern, text)
            if match:
                op, args = candidate, match.groups()
                break
        if op is None:
            fail("invalid instruction syntax", span,
                 "One instruction per line; e.g. move y <- x or borrow r = &mut x. No semicolons.")
        if op == "borrow":
            args = (args[0], "mutable" if args[1] else "shared", args[2])
            require(args[0], ("ref",), span)
            require(args[2], ("owner",), span)
        elif op in {"new", "move"}:
            for name in args:
                require(name, ("owner",), span)
        elif op in {"use", "write", "drop"}:
            require(args[0], ("owner", "ref"), span)
        elif op == "set":
            require(args[0], ("bool",), span)
            rhs = args[1].lstrip("!")
            if rhs not in {"true", "false"}:
                require(rhs, ("bool", "input"), span)
        elif op == "branch":
            require(args[0], ("bool", "input"), span)
        instruction = Instruction(len(instructions), op, tuple(args), span, current, text)
        blocks[current].append(instruction.id)
        instructions.append(instruction)
        if len(instructions) > MAX_NODES:
            fail(f"program exceeds {MAX_NODES} instructions", span)
    if current is None:
        fail("program has no blocks", Span(1, 1, 1))
    if not blocks[current] or instructions[blocks[current][-1]].op not in TERMINATORS:
        fail(f"block '{current}' needs branch, jump or return", block_spans[current])
    if entry_name is None:
        fail("missing entry declaration", Span(1, 1, 1), "Add entry start before the first block.")
    if entry_name not in blocks:
        fail(f"unknown entry block '{entry_name}'", entry_span)
    successors = []
    for node in instructions:
        labels = node.args[1:] if node.op == "branch" else node.args if node.op == "jump" else ()
        for target in labels:
            if target not in blocks:
                fail(f"unknown target block '{target}'", node.span)
        if labels:
            successors.append(tuple(blocks[target][0] for target in labels))
        elif node.op == "return":
            successors.append(())
        else:
            successors.append((node.id + 1,))
    return Program(source, filename, symbols, tuple(sorted(inputs)), booleans,
                   {k: tuple(v) for k, v in blocks.items()}, blocks[entry_name][0],
                   tuple(instructions), tuple(successors))
