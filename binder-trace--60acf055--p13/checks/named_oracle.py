"""Independent named-tree reference. No imports from the product."""
import re


def variable(name):
    return ("v", name)


def abstraction(name, body):
    return ("l", name, body)


def application(fn, arg):
    return ("a", fn, arg)


def source(t):
    if t[0] == "v":
        return t[1]
    if t[0] == "l":
        return f"(λ{t[1]}.{source(t[2])})"
    return f"({source(t[1])} {source(t[2])})"


def read(s):
    # Used on product readback, separately from its parser and name generator.
    tokens = re.findall(r"[A-Za-z_][A-Za-z_0-9']*|[^\s]", s)[::-1]

    def atom():
        word = tokens.pop()
        if word == "(":
            result = expression()
            assert tokens.pop() == ")"
            return result
        if word in ("λ", "\\"):
            names = []
            while tokens[-1] != ".":
                names.append(tokens.pop())
            tokens.pop()
            result = expression()
            for name in reversed(names):
                result = abstraction(name, result)
            return result
        assert re.fullmatch(r"[A-Za-z_][A-Za-z_0-9']*", word)
        return variable(word)

    def expression():
        result = atom()
        while tokens and tokens[-1] != ")":
            result = application(result, atom())
        return result

    result = expression()
    assert not tokens
    return result


def names(t, *, free):
    if t[0] == "v":
        return {t[1]}
    if t[0] == "a":
        return names(t[1], free=free) | names(t[2], free=free)
    inside = names(t[2], free=free)
    return inside - {t[1]} if free else inside | {t[1]}


def substitute(t, x, replacement):
    if t[0] == "v":
        return replacement if t[1] == x else t
    if t[0] == "a":
        return application(substitute(t[1], x, replacement), substitute(t[2], x, replacement))
    _, binder, body = t
    if binder == x or x not in names(body, free=True):
        return t
    if binder in names(replacement, free=True):
        avoid = names(t, free=False) | names(replacement, free=False) | {x}
        new = binder + "'"
        while new in avoid:
            new += "'"
        body = substitute(body, binder, variable(new))
        binder = new
    return abstraction(binder, substitute(body, x, replacement))


def equivalent(t, u, left=None, right=None):
    left, right = left or {}, right or {}
    if t[0] != u[0]:
        return False
    if t[0] == "v":
        return left.get(t[1], t[1]) == right.get(u[1], u[1])
    if t[0] == "a":
        return equivalent(t[1], u[1], left, right) and equivalent(t[2], u[2], left, right)
    token = object()
    return equivalent(t[2], u[2], {**left, t[1]: token}, {**right, u[1]: token})


def redexes(t, path=""):
    if t[0] == "a":
        if t[1][0] == "l":
            yield path
        yield from redexes(t[1], path + "L")
        yield from redexes(t[2], path + "R")
    if t[0] == "l":
        yield from redexes(t[2], path + "B")


def select(t, strategy):
    candidates = list(redexes(t))
    if strategy == "outer":
        return next(iter(candidates), None)
    for path in candidates:
        if not any(other != path and other.startswith(path) for other in candidates):
            return path
    return None


def rewrite(t, path):
    if not path:
        fn, arg = t[1:]
        return substitute(fn[2], fn[1], arg)
    if path[0] == "B":
        return abstraction(t[1], rewrite(t[2], path[1:]))
    if path[0] == "L":
        return application(rewrite(t[1], path[1:]), t[2])
    return application(t[1], rewrite(t[2], path[1:]))
