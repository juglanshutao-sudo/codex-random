"""Infer principal types for the pure, rank-one Lineage expression language."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys

from syntax import Expr, Parser, Problem


@dataclass(eq=False)
class Variable:
    link: Type | None = None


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


def resolve(typ):
    trail = []
    while isinstance(typ, Variable) and typ.link is not None:
        trail.append(typ)
        typ = typ.link
    for step in trail:
        step.link = typ
    return typ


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


def instantiate(scheme):
    if not scheme.bound:
        return scheme.body
    copies = {var: Variable() for var in scheme.bound}

    def copy(typ):
        typ = resolve(typ)
        if typ in copies:
            return copies[typ]
        if isinstance(typ, Constructor) and typ.args:
            copies[typ] = Constructor(typ.tag, tuple(copy(child) for child in typ.args))
            return copies[typ]
        return typ
    return copy(scheme.body)


def generalize(typ, env):
    candidates = free(typ)
    if candidates:
        for scheme in env.values():
            candidates.difference_update(free(scheme.body) - scheme.bound)
    return Scheme(frozenset(candidates), typ)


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


def unify(first, second, site: Expr, reason):
    work = [(first, second)]
    seen = set()
    while work:
        a, b = (resolve(item) for item in work.pop())
        if a is b or (a, b) in seen:
            continue
        seen.add((a, b))
        if isinstance(b, Variable) and not isinstance(a, Variable):
            a, b = b, a
        if isinstance(a, Variable):
            if a in free(b):
                names = {}
                raise Problem("infinite-type",
                              f"{reason} would equate {display(a, names)} with {display(b, names)}",
                              site.start, site.end)
            a.link = b
        elif a.tag == b.tag:
            work.extend(reversed(list(zip(a.args, b.args))))
        else:
            names = {}
            raise Problem("type-mismatch", f"{reason} requires {display(a, names)}, found {display(b, names)}",
                          site.start, site.end)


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
        scheme = generalize(infer(definition, env), env)
        return infer(body, {**env, node.name: scheme})
    if kind == "pair":
        left, right = node.children
        return pair(infer(left, env), infer(right, env))
    if kind == "if":
        cond, yes, no = node.children
        unify(BOOL, infer(cond, env), cond, "condition")
        result = infer(yes, env)
        unify(result, infer(no, env), no, "else branch")
        return result
    callee, argument = node.children
    function = resolve(infer(callee, env))
    if isinstance(function, Constructor) and function.tag != "->":
        raise Problem("not-callable", f"a value of type {display(function)} cannot be applied",
                      callee.start, callee.end)
    if isinstance(function, Variable):
        domain, result = Variable(), Variable()
        function.link = arrow(domain, result)
    else:
        domain, result = function.args
    unify(domain, infer(argument, env), argument, "argument")
    return result


def principal(source):
    """Return a normalized principal type, or raise Problem with a character span."""
    try:
        return display(infer(Parser(source).program(), prelude()))
    except (RecursionError, OverflowError) as exc:
        raise Problem("limit", "expression nesting or expanded type exceeds the inference limit",
                      0, 0) from exc


def diagnostic(name, source, issue):
    line = source.count("\n", 0, issue.start) + 1
    line_start = source.rfind("\n", 0, issue.start) + 1
    column = issue.start - line_start + 1
    text = source[line_start:].partition("\n")[0]
    before = text[:column-1].expandtabs(4)
    marked = text[:min(len(text), issue.end-line_start)].expandtabs(4)
    marker = " " * len(before) + "^" * max(1, len(marked) - len(before))
    return f"{name}:{line}:{column}: {issue.code}: {issue}\n{text.expandtabs(4)}\n{marker}"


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
