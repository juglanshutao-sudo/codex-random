"""Locally nameless terms, scope-aware readback, and full beta reduction."""
from __future__ import annotations

from dataclasses import dataclass, field
import re

MAX_NODES = 2048
MAX_DEPTH = 100
MAX_SOURCE = 256_000
MAX_STEPS = 100


class Limit(ValueError):
    """A finite representation bound was reached."""


def check_shape(size, depth):
    if size > MAX_NODES or depth > MAX_DEPTH:
        raise Limit(f"term exceeds {MAX_NODES} nodes or {MAX_DEPTH} levels")


@dataclass(frozen=True)
class Free:
    name: str
    size = depth = 1


@dataclass(frozen=True)
class Bound:
    index: int
    size = depth = 1


@dataclass(frozen=True)
class Lam:
    body: Term
    size: int = field(init=False, compare=False)
    depth: int = field(init=False, compare=False)

    def __post_init__(self):
        size, depth = 1 + self.body.size, 1 + self.body.depth
        check_shape(size, depth)
        object.__setattr__(self, "size", size)
        object.__setattr__(self, "depth", depth)


@dataclass(frozen=True)
class App:
    fn: Term
    arg: Term
    size: int = field(init=False, compare=False)
    depth: int = field(init=False, compare=False)

    def __post_init__(self):
        size = 1 + self.fn.size + self.arg.size
        depth = 1 + max(self.fn.depth, self.arg.depth)
        check_shape(size, depth)
        object.__setattr__(self, "size", size)
        object.__setattr__(self, "depth", depth)


Term = Free | Bound | Lam | App
NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9']*")
LEX = re.compile(r"\s+|[λ\\().]|[A-Za-z_][A-Za-z_0-9']*|.", re.DOTALL)


class Reader:
    def __init__(self, source):
        if len(source) > MAX_SOURCE:
            raise Limit(f"source exceeds {MAX_SOURCE} characters")
        self.source = source
        self.tokens = (m for m in LEX.finditer(source) if not m[0].isspace())
        self.advance()

    def advance(self):
        self.match = next(self.tokens, None)
        self.word = self.match[0] if self.match else ""

    def error(self, reason):
        offset = self.match.start() if self.match else len(self.source)
        line = self.source.count("\n", 0, offset) + 1
        col = offset - self.source.rfind("\n", 0, offset)
        got = repr(self.word) if self.word else "end of input"
        raise ValueError(f"line {line}, column {col}: {reason}; found {got}")

    def name(self):
        if not NAME.fullmatch(self.word):
            self.error("expected variable name")
        if len(self.word) > 64:
            self.error("name exceeds 64 characters")
        result = self.word
        self.advance()
        return result

    def expression(self, scope, level=0):
        if level > 220:
            raise Limit("syntax nesting exceeds 220")
        if self.word in ("λ", "\\"):
            self.advance()
            binders = [self.name()]
            while NAME.fullmatch(self.word):
                binders.append(self.name())
                if len(binders) >= MAX_DEPTH:
                    raise Limit(f"term exceeds {MAX_DEPTH} levels")
            if self.word != ".":
                self.error("expected '.' after binder")
            self.advance()
            result = self.expression(tuple(reversed(binders)) + scope, level + 1)
            for _ in binders:
                result = Lam(result)
            return result
        result = self.atom(scope, level)
        while self.word == "(" or NAME.fullmatch(self.word):
            result = App(result, self.atom(scope, level))
        return result

    def atom(self, scope, level):
        if self.word == "(":
            self.advance()
            result = self.expression(scope, level + 1)
            if self.word != ")":
                self.error("expected ')'")
            self.advance()
            return result
        name = self.name()
        return Bound(scope.index(name)) if name in scope else Free(name)


def parse(source):
    reader = Reader(source)
    term = reader.expression(())
    if reader.word:
        reader.error("unexpected token (parenthesize lambda operands)")
    return term


def free_names(t):
    if isinstance(t, Free):
        return {t.name}
    if isinstance(t, Bound):
        return set()
    if isinstance(t, Lam):
        return free_names(t.body)
    return free_names(t.fn) | free_names(t.arg)


def locate(t, path):
    """Follow a path in a valid syntax tree, tracking the active scope depth."""
    depth = 0
    for direction in path:
        if direction == "B" and isinstance(t, Lam):
            t = t.body
            depth += 1
        elif direction == "L" and isinstance(t, App):
            t = t.fn
        elif direction == "R" and isinstance(t, App):
            t = t.arg
        else:
            raise ValueError("invalid syntax-tree path")
    return t, depth


def render(t, *, indices=False, highlight=None, at=""):
    """Render the entire tree so even a selected open subterm has its context."""
    forbidden = free_names(t)
    names = []
    counter = 0
    while len(names) < t.depth:
        candidate = f"v{counter}"
        counter += 1
        if candidate not in forbidden:
            names.append(candidate)

    def visit(node, depth, precedence, path):
        if isinstance(node, Bound):
            return f"#{node.index}" if indices else names[depth - node.index - 1]
        if isinstance(node, Free):
            return f"'{node.name}" if indices else node.name
        if isinstance(node, Lam):
            binder = "" if indices else names[depth]
            value = f"λ{binder}." + visit(node.body, depth + 1, 0, path + "B")
            own = 0
        else:
            left = visit(node.fn, depth, 1, path + "L")
            right = visit(node.arg, depth, 2, path + "R")
            value = left + " " + right
            own = 1
        if path == highlight:
            return "⟦" + value + "⟧"
        return "(" + value + ")" if own < precedence else value

    selected, depth = locate(t, at)
    return visit(selected, depth, 0, at)


def shift(t, amount, cutoff=0):
    """Move external bound references across new binders, preserving local ones."""
    if not amount or isinstance(t, Free):
        return t
    if isinstance(t, Bound):
        return Bound(t.index + amount) if t.index >= cutoff else t
    if isinstance(t, Lam):
        return Lam(shift(t.body, amount, cutoff + 1))
    return App(shift(t.fn, amount, cutoff), shift(t.arg, amount, cutoff))


def instantiate(body, argument):
    lifted = {0: argument}

    def visit(t, depth):
        if isinstance(t, Free):
            return t
        if isinstance(t, Bound):
            if t.index == depth:
                if depth not in lifted:
                    lifted[depth] = shift(argument, depth)
                return lifted[depth]
            return Bound(t.index - 1) if t.index > depth else t
        if isinstance(t, Lam):
            return Lam(visit(t.body, depth + 1))
        return App(visit(t.fn, depth), visit(t.arg, depth))

    return visit(body, 0)


def choose(t, strategy):
    """Preorder or postorder traversal. Both descend under abstractions."""
    if strategy not in ("outer", "inner"):
        raise ValueError("strategy must be outer or inner")

    def search(node, path):
        if isinstance(node, Lam):
            return search(node.body, path + "B")
        if not isinstance(node, App):
            return None
        redex = isinstance(node.fn, Lam)
        if strategy == "outer" and redex:
            return path
        for child, branch in ((node.fn, "L"), (node.arg, "R")):
            selected = search(child, path + branch)
            if selected is not None:
                return selected
        return path if redex else None

    return search(t, "")


def contract(t, path):
    if not path:
        return instantiate(t.fn.body, t.arg)
    turn, rest = path[0], path[1:]
    if turn == "B":
        return Lam(contract(t.body, rest))
    if turn == "L":
        return App(contract(t.fn, rest), t.arg)
    return App(t.fn, contract(t.arg, rest))


def frames(source, strategy, budget):
    if type(budget) is not int or not 0 <= budget <= MAX_STEPS:
        raise ValueError(f"budget must be an integer from 0 to {MAX_STEPS}")
    term = parse(source)
    for number in range(budget + 1):
        path = choose(term, strategy)
        if path is None:
            yield term, None, "normal_form"
            return
        if number == budget:
            yield term, path, "step_limit"
            return
        try:
            result = contract(term, path)
        except Limit:
            yield term, path, "term_limit"
            return
        yield term, path, "reduce"
        term = result
