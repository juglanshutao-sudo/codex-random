"""Infer principal types for the pure, rank-one Lineage expression language."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys

from syntax import Expr, Parser, Problem


@dataclass(frozen=True)
class Origin:
    start: int
    end: int
    message: str

    @classmethod
    def at(cls, node, message):
        return cls(node.start, node.end, message)


@dataclass(eq=False)
class Variable:
    link: Type | None = None
    origin: Origin | None = None


@dataclass(frozen=True, eq=False)
class Constructor:
    tag: str
    args: tuple[Type, ...] = ()


Type = Variable | Constructor
INT = Constructor("Int")
BOOL = Constructor("Bool")


def arrow(domain, codomain):
    return Constructor("->", (domain, codomain))


def pair(left, right):
    return Constructor("pair", (left, right))


def trace(typ):
    trail = []
    while isinstance(typ, Variable) and typ.link is not None:
        trail.append(typ)
        typ = typ.link
    # Keep the explanation nearest the final representative as links compress.
    origin = None
    for step in reversed(trail):
        origin = origin or step.origin
        step.link, step.origin = typ, origin
    return typ, origin


def resolve(typ):
    return trace(typ)[0]


def free(typ):
    pending = [typ]
    variables, seen = set(), set()
    while pending:
        item = resolve(pending.pop())
        if item in seen:
            continue
        seen.add(item)
        if isinstance(item, Variable):
            variables.add(item)
        else:
            pending.extend(item.args)
    return variables


@dataclass(frozen=True)
class Scheme:
    bound: frozenset
    body: Type
    origin: Origin | None = None


def instantiate(scheme):
    copies = {var: Variable() for var in scheme.bound}

    def copy(typ):
        if typ in copies:
            return copies[typ]
        if isinstance(typ, Variable) and typ.link is not None:
            copies[typ] = Variable(copy(typ.link), typ.origin)
        elif isinstance(typ, Constructor) and typ.args:
            copies[typ] = Constructor(typ.tag, tuple(copy(child) for child in typ.args))
        return copies.get(typ, typ)
    body = copy(scheme.body) if copies else scheme.body
    return Variable(body, scheme.origin) if scheme.origin else body


def generalize(typ, env, origin):
    candidates = free(typ)
    if candidates:
        for scheme in env.values():
            candidates.difference_update(free(scheme.body) - scheme.bound)
    return Scheme(frozenset(candidates), typ, origin)


def display(typ, names=None):
    names = {} if names is None else names
    budget = 8192

    def visit(item, parens=False):
        nonlocal budget
        budget -= 1
        if budget < 0:
            raise OverflowError("expanded type exceeds 8192 nodes")
        item = resolve(item)
        if isinstance(item, Variable):
            if item not in names:
                index = len(names)
                names[item] = "'" + chr(97 + index % 26) + (str(index // 26) if index >= 26 else "")
            return names[item]
        if not item.args:
            return item.tag
        left, right = item.args
        if item.tag == "pair":
            return f"({visit(left)}, {visit(right)})"
        text = f"{visit(left, True)} -> {visit(right)}"
        return f"({text})" if parens else text
    return visit(typ)


def diagnostic_type(typ, names=None):
    try:
        return display(typ, names)
    except (OverflowError, RecursionError):
        return "<large type abbreviated>"


def related_sites(site, *origins):
    return tuple(dict.fromkeys(origin for origin in origins if origin and
                               (origin.start, origin.end) != (site.start, site.end)))


def unify(first, second, site: Expr, reason, expected_origin=None):
    work = [(first, second, expected_origin, None)]
    seen = set()
    while work:
        left, right, inherited_left, inherited_right = work.pop()
        a, origin_a = trace(left)
        b, origin_b = trace(right)
        origin_a, origin_b = origin_a or inherited_left, origin_b or inherited_right
        if a is b or (a, b) in seen:
            continue
        seen.add((a, b))
        if isinstance(b, Variable) and not isinstance(a, Variable):
            a, b = b, a
            origin_a, origin_b = origin_b, origin_a
        if isinstance(a, Variable):
            if a in free(b):
                names = {}
                raise Problem("infinite-type",
                              f"{reason} would equate {diagnostic_type(a, names)} with {diagnostic_type(b, names)}",
                              site.start, site.end, related_sites(site, origin_a, origin_b))
            a.link = b
            a.origin = Origin.at(site, f"earlier {reason} constraint")
        elif a.tag == b.tag:
            for left_child, right_child in reversed(list(zip(a.args, b.args))):
                work.append((left_child, right_child, origin_a, origin_b))
        else:
            names = {}
            raise Problem("type-mismatch",
                          f"{reason} requires {diagnostic_type(a, names)}, found {diagnostic_type(b, names)}",
                          site.start, site.end, related_sites(site, origin_a, origin_b))


def prelude():
    left, right = Variable(), Variable()
    both = frozenset((left, right))
    return {
        "fst": Scheme(both, arrow(pair(left, right), left)),
        "snd": Scheme(both, arrow(pair(left, right), right)),
        "succ": Scheme(frozenset(), arrow(INT, INT)),
        "not": Scheme(frozenset(), arrow(BOOL, BOOL)),
    }


def infer(node, env):
    kind = node.kind
    if kind == "int":
        return INT
    if kind in ("true", "false"):
        return BOOL
    if kind == "name":
        if node.name not in env:
            raise Problem("unbound-name", f"{node.name!r} has no binding here", node.start, node.end)
        return instantiate(env[node.name])
    if kind == "fun":
        parameter = Variable()
        scope = {**env, node.name: Scheme(frozenset(), parameter)}
        return arrow(parameter, infer(node.children[0], scope))
    if kind == "let":
        definition, body = node.children
        scheme = generalize(infer(definition, env), env,
                            Origin.at(definition, f"definition of {node.name!r}"))
        return infer(body, {**env, node.name: scheme})
    if kind == "pair":
        left, right = node.children
        return pair(infer(left, env), infer(right, env))
    if kind == "if":
        cond, yes, no = node.children
        unify(BOOL, infer(cond, env), cond, "condition")
        result = infer(yes, env)
        unify(result, infer(no, env), no, "else branch", Origin.at(yes, "type of the then branch"))
        return result
    callee, argument = node.children
    function, origin = trace(infer(callee, env))
    if isinstance(function, Constructor) and function.tag != "->":
        raise Problem("not-callable", f"a value of type {diagnostic_type(function)} cannot be applied",
                      callee.start, callee.end, related_sites(callee, origin))
    if isinstance(function, Variable):
        domain, result = Variable(), Variable()
        function.link = arrow(domain, result)
        function.origin = Origin.at(callee, "earlier use as a function")
    else:
        domain, result = function.args
    unify(domain, infer(argument, env), argument, "argument", origin)
    return result


def principal(source):
    """Return a normalized principal type, or raise Problem with a character span."""
    parser = Parser(source)
    try:
        root = parser.program()
    except RecursionError as exc:
        token = parser.current
        raise Problem("parse-limit", "expression nesting exceeds the parser limit",
                      token.start, token.end) from exc
    try:
        result = infer(root, prelude())
    except RecursionError as exc:
        raise Problem("inference-limit", "expression or type nesting exceeds the inference limit",
                      root.start, root.end) from exc
    # A sequence of declarations returns the type of its trailing expression.
    site = root
    while site.kind == "let":
        site = site.children[1]
    try:
        return display(result)
    except (OverflowError, RecursionError) as exc:
        raise Problem("render-limit", "inference succeeded; the result exceeds the type printer's "
                      "nesting limit or 8192 expanded nodes", site.start, site.end) from exc



def excerpt(name, source, issue, label):
    line = source.count("\n", 0, issue.start) + 1
    line_start = source.rfind("\n", 0, issue.start) + 1
    column = issue.start - line_start + 1
    text = source[line_start:].partition("\n")[0]
    before = text[:column-1].expandtabs(4)
    marked = text[:min(len(text), issue.end-line_start)].expandtabs(4)
    marker = " " * len(before) + "^" * max(1, len(marked) - len(before))
    return f"{name}:{line}:{column}: {label}\n{text.expandtabs(4)}\n{marker}"


def diagnostic(name, source, issue):
    chunks = [excerpt(name, source, issue, f"{issue.code}: {issue}")]
    for note in issue.related:
        chunks.append(excerpt(name, source, note, f"note: {note.message}"))
    return "\n".join(chunks)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("file", nargs="?", help="UTF-8 expression file (default: stdin)")
    inputs.add_argument("-e", "--expression", help="expression to check")
    args = parser.parse_args(argv)
    try:
        if args.expression is not None:
            name, source = "<expression>", args.expression
        elif args.file and args.file != "-":
            name, source = args.file, Path(args.file).read_text(encoding="utf-8")
        else:
            name, source = "<stdin>", sys.stdin.read()
        print(principal(source))
    except Problem as issue:
        print(diagnostic(name, source, issue), file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as issue:
        print(f"input error: {issue}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
