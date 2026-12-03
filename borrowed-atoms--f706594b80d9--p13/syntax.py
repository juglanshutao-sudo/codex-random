"""Finite nominal trees and their line-oriented surface language."""
from __future__ import annotations

from dataclasses import dataclass
import re

# Maps omit fixed points. Composition outer ∘ inner acts right to left.
Perm = tuple[tuple[str, str], ...]


def compose(outer: Perm, inner: Perm) -> Perm:
    a, b = dict(outer), dict(inner)
    images = {x: a.get(b.get(x, x), b.get(x, x)) for x in a.keys() | b.keys()}
    return tuple(sorted((x, y) for x, y in images.items() if x != y))


def inverse(p: Perm) -> Perm:
    return tuple(sorted((y, x) for x, y in p))


def swap(a: str, b: str) -> Perm:
    return () if a == b else tuple(sorted(((a, b), (b, a))))


def swaps_text(p: Perm) -> str:
    images = dict(p)
    seen = set()
    parts = []
    for first in sorted(images):
        if first in seen:
            continue
        seen.add(first)
        tail = []
        nxt = images[first]
        while nxt != first:
            tail.append(nxt)
            seen.add(nxt)
            nxt = images[nxt]
        parts.extend(f"({first} {x})" for x in reversed(tail))
    return "".join(parts)


@dataclass(frozen=True)
class Atom:
    name: str


@dataclass(frozen=True)
class Var:
    name: str
    perm: Perm = ()


@dataclass(frozen=True)
class Abs:
    binder: str
    body: Term


@dataclass(frozen=True)
class App:
    name: str
    args: tuple[Term, ...]


Term = Atom | Var | Abs | App


def show(t: Term) -> str:
    if isinstance(t, Atom):
        return t.name
    if isinstance(t, Var):
        return (swaps_text(t.perm) + "*" if t.perm else "") + t.name
    if isinstance(t, Abs):
        return f"[{t.binder}]{show(t.body)}"
    return t.name + "(" + ", ".join(map(show, t.args)) + ")"


def variables(t: Term) -> set[str]:
    if isinstance(t, Var):
        return {t.name}
    if isinstance(t, Abs):
        return variables(t.body)
    if isinstance(t, App):
        return set().union(*(variables(x) for x in t.args))
    return set()


@dataclass(frozen=True)
class Goal:
    left: Term
    op: str
    right: Term
    source: str

    def statement(self):
        return f"{show(self.left)} {self.op} {show(self.right)}"


TOKEN = re.compile(r"\s+|[a-zA-Z][a-zA-Z0-9_]*|:=|[][()*,=#]")
ATOM = re.compile(r"[a-z][a-zA-Z0-9_]*\Z")
VAR = re.compile(r"[A-Z][a-zA-Z0-9_]*\Z")


class InputError(ValueError):
    pass


class Reader:
    def __init__(self, line: str, number: int):
        self.line, self.number = line, number
        self.tokens = []
        pos = 0
        while pos < len(line):
            match = TOKEN.match(line, pos)
            if not match:
                raise InputError(f"line {number}, column {pos+1}: unexpected {line[pos]!r}")
            if not match[0].isspace():
                self.tokens.append((match[0], pos+1))
            pos = match.end()
        self.tokens.append(("", len(line)+1))
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos][0]

    def error(self, message):
        raise InputError(f"line {self.number}, column {self.tokens[self.pos][1]}: {message}")

    def take(self, expected):
        if self.peek() != expected:
            self.error(f"expected {expected!r}, saw {self.peek() or 'end of line'!r}")
        self.pos += 1

    def name(self, pattern, description):
        name = self.peek()
        if not pattern.fullmatch(name):
            self.error(f"expected {description}")
        self.pos += 1
        return name

    def term(self) -> Term:
        if self.peek() == "[":
            self.take("[")
            a = self.name(ATOM, "binder atom")
            self.take("]")
            return Abs(a, self.term())
        if self.peek() == "(":
            p: Perm = ()
            while self.peek() == "(":
                self.take("(")
                a = self.name(ATOM, "first atom of swap")
                b = self.name(ATOM, "second atom of swap")
                self.take(")")
                p = compose(p, swap(a, b))
            self.take("*")
            return Var(self.name(VAR, "metavariable after permutation"), p)
        if VAR.fullmatch(self.peek()):
            return Var(self.name(VAR, "metavariable"))
        name = self.name(ATOM, "atom, constructor, abstraction or metavariable")
        if self.peek() != "(":
            return Atom(name)
        self.take("(")
        args = []
        if self.peek() != ")":
            args.append(self.term())
            while self.peek() == ",":
                self.take(",")
                args.append(self.term())
        self.take(")")
        return App(name, tuple(args))


def readers(text):
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.partition("//")[0]
        if line.strip():
            yield Reader(line, i)


def problem(text: str) -> list[Goal]:
    goals = []
    for r in readers(text):
        left = r.term()
        op = r.peek()
        if op not in {"=", "#"}:
            r.error("expected '=' or '#'")
        if op == "#" and not isinstance(left, Atom):
            r.error("freshness requires an atom to the left of '#'")
        r.take(op)
        right = r.term()
        r.take("")
        goals.append(Goal(left, op, right, f"L{r.number}"))
    return goals


def assignment(text: str) -> dict[str, Term]:
    result = {}
    for r in readers(text):
        name = r.name(VAR, "assignment variable")
        if name in result:
            r.error(f"duplicate assignment to {name}")
        r.take(":=")
        term = r.term()
        if variables(term):
            r.error(f"expected a ground term for {name}")
        r.take("")
        result[name] = term
    return result
