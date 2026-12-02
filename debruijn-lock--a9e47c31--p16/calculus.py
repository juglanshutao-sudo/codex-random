"""Locally nameless untyped lambda calculus. Indices count from zero."""
from __future__ import annotations

from dataclasses import dataclass, field
import re

MAX_CHARS = 16_384
MAX_DEPTH = 120
MAX_NODES = 4_096
MAX_STEPS = 256
NAME_PATTERN = r"[A-Za-z_][A-Za-z_0-9']*"
NAME = re.compile(NAME_PATTERN)
TOKEN = re.compile(r"\s+|" + NAME_PATTERN + r"|.", re.DOTALL)


class LimitError(ValueError):
    """The requested evaluation exceeds a documented structural bound."""


class Term:
    size = 1
    height = 1


@dataclass(frozen=True, slots=True)
class Free(Term):
    name: str

    def __post_init__(self):
        if not NAME.fullmatch(self.name):
            raise ValueError("invalid free variable name")


@dataclass(frozen=True, slots=True)
class Bound(Term):
    index: int

    def __post_init__(self):
        if self.index < 0:
            raise ValueError("negative de Bruijn index")


def shape(term, size, height):
    if size > MAX_NODES or height > MAX_DEPTH:
        raise LimitError(f"term exceeds {MAX_NODES} nodes or {MAX_DEPTH} levels")
    object.__setattr__(term, "size", size)
    object.__setattr__(term, "height", height)


@dataclass(frozen=True, slots=True)
class Lam(Term):
    body: Term
    size: int = field(init=False, repr=False, compare=False)
    height: int = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        shape(self, 1 + self.body.size, 1 + self.body.height)


@dataclass(frozen=True, slots=True)
class App(Term):
    fn: Term
    arg: Term
    size: int = field(init=False, repr=False, compare=False)
    height: int = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        shape(self, 1 + self.fn.size + self.arg.size, 1 + max(self.fn.height, self.arg.height))


def parse(source: str) -> Term:
    if len(source) > MAX_CHARS:
        raise LimitError(f"source exceeds {MAX_CHARS} characters")
    tokens = [(match.group(), match.start()) for match in TOKEN.finditer(source)
              if not match.group().isspace()]
    tokens.append(("", len(source)))
    pos = 0

    def error(message):
        offset = tokens[pos][1]
        start = source.rfind("\n", 0, offset) + 1
        stop = source.find("\n", offset)
        line = source[start:len(source) if stop < 0 else stop]
        column = offset - start + 1
        line_number = source.count("\n", 0, offset) + 1
        raise ValueError(f"line {line_number}, column {column}: {message}\n{line}\n{' ' * (column-1)}^")

    def expr(env, depth):
        nonlocal pos
        if depth > MAX_DEPTH:
            raise LimitError(f"syntax nesting exceeds {MAX_DEPTH} levels")
        if tokens[pos][0] in ("λ", "\\"):
            pos += 1
            binders = []
            while NAME.fullmatch(tokens[pos][0]):
                binders.append(tokens[pos][0])
                pos += 1
            if not binders:
                error("expected binder name")
            if tokens[pos][0] != ".":
                error("expected '.' after binder list")
            pos += 1
            if len(binders) + len(env) >= MAX_DEPTH:
                raise LimitError(f"binder nesting exceeds {MAX_DEPTH - 1} levels")
            body = expr((*reversed(binders), *env), depth + 1)
            for _ in binders:
                body = Lam(body)
            return body
        term = None
        while True:
            token = tokens[pos][0]
            if token == "(":
                pos += 1
                atom = expr(env, depth + 1)
                if tokens[pos][0] != ")":
                    error("expected ')'")
                pos += 1
            elif NAME.fullmatch(token):
                atom = Bound(env.index(token)) if token in env else Free(token)
                pos += 1
            else:
                break
            term = atom if term is None else App(term, atom)
        if term is None:
            error("expected a variable, parenthesized term, or lambda")
        return term

    term = expr((), 0)
    if tokens[pos][0]:
        error(f"unexpected token {tokens[pos][0]!r}")
    return term


def shift(term: Term, delta: int, cutoff: int = 0) -> Term:
    """Move surrounding references across delta binders, keeping local binders fixed."""
    if cutoff < 0:
        raise ValueError("negative shift cutoff")
    if isinstance(term, Bound) and term.index >= cutoff:
        if term.index + delta < cutoff:
            raise ValueError("shift would remove a referenced binder")
        return Bound(term.index + delta)
    if isinstance(term, Lam):
        return Lam(shift(term.body, delta, cutoff + 1))
    if isinstance(term, App):
        return App(shift(term.fn, delta, cutoff), shift(term.arg, delta, cutoff))
    return term


def substitute(term: Term, index: int, replacement: Term) -> Term:
    """Replace the given surrounding index, without removing its binder."""
    if index < 0:
        raise ValueError("negative substitution index")
    lifted = {0: replacement}

    def visit(node, depth):
        if isinstance(node, Bound) and node.index == index + depth:
            if depth not in lifted:
                lifted[depth] = shift(replacement, depth)
            return lifted[depth]
        if isinstance(node, Lam):
            return Lam(visit(node.body, depth + 1))
        if isinstance(node, App):
            return App(visit(node.fn, depth), visit(node.arg, depth))
        return node
    return visit(term, 0)


def free_names(term):
    if isinstance(term, Free):
        return {term.name}
    if isinstance(term, Lam):
        return free_names(term.body)
    if isinstance(term, App):
        return free_names(term.fn) | free_names(term.arg)
    return set()


def named(term: Term) -> str:
    reserved = free_names(term)

    def render(node, env, serial, precedence):
        if isinstance(node, Bound):
            if node.index >= len(env):
                raise ValueError(f"dangling index #{node.index} at binder depth {len(env)}")
            return env[node.index]
        if isinstance(node, Free):
            return node.name
        if isinstance(node, Lam):
            while f"x{serial}" in reserved:
                serial += 1
            name = f"x{serial}"
            value = f"λ{name}. " + render(node.body, (name, *env), serial + 1, 0)
            parenthesize = precedence > 0
        else:
            value = render(node.fn, env, serial, 1) + " " + render(node.arg, env, serial, 2)
            parenthesize = precedence > 1
        if parenthesize:
            value = "(" + value + ")"
        if len(value) > MAX_CHARS:
            raise LimitError(f"canonical named term exceeds {MAX_CHARS} characters")
        return value
    return render(term, (), 0, 0)


def indexed(term: Term) -> str:
    if isinstance(term, Free):
        return "$" + term.name
    if isinstance(term, Bound):
        return "#" + str(term.index)
    if isinstance(term, Lam):
        return "(λ " + indexed(term.body) + ")"
    return "(" + indexed(term.fn) + " " + indexed(term.arg) + ")"


def view(term):
    return {"named": named(term), "db": indexed(term)}


def redex(term):
    """Return the path and subtree of the first redex in normal order."""
    pending = [((), term)]
    while pending:
        path, node = pending.pop()
        if isinstance(node, App):
            if isinstance(node.fn, Lam):
                return path, node
            pending.extend([(path + ("arg",), node.arg), (path + ("fn",), node.fn)])
        elif isinstance(node, Lam):
            pending.append((path + ("body",), node.body))
    return None


def replace_at(term, path, replacement):
    if not path:
        return replacement
    branch, *tail = path
    if branch == "body":
        return Lam(replace_at(term.body, tail, replacement))
    if branch == "fn":
        return App(replace_at(term.fn, tail, replacement), term.arg)
    return App(term.fn, replace_at(term.arg, tail, replacement))


def run(term: Term, steps: int) -> dict:
    if not 0 <= steps <= MAX_STEPS:
        raise ValueError(f"steps must be between 0 and {MAX_STEPS}")
    report = {"initial": view(term), "trace": []}
    while True:
        found = redex(term)
        if found is None or len(report["trace"]) == steps:
            break
        path, app = found
        reduced = shift(substitute(app.fn.body, 0, shift(app.arg, 1)), -1)
        term = replace_at(term, path, reduced)
        report["trace"].append({"path": ".".join(("root", *path)), "redex_db": indexed(app),
                                "contractum_db": indexed(reduced), "after": view(term)})
    report.update(status="normal" if found is None else "budget", steps=len(report["trace"]),
                  final=view(term), free=sorted(free_names(term)),
                  next_path=None if found is None else ".".join(("root", *found[0])))
    return report
