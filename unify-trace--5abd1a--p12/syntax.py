"""First-order terms in a hash-consed arena; positions belong to occurrences."""
import re
from dataclasses import dataclass

TOKEN = re.compile(r"\s+|\?[A-Za-z_][A-Za-z_0-9]*|[A-Za-z_][A-Za-z_0-9]*|[=(),]|.")
NAME = re.compile(r"\??[A-Za-z_][A-Za-z_0-9]*\Z")


class InputError(ValueError):
    pass


class Arena:
    def __init__(self):
        self.nodes = []
        self.index = {}

    def make(self, name, children=()):
        key = name, tuple(children)
        if key not in self.index:
            self.index[key] = len(self.nodes)
            self.nodes.append(key)
        return self.index[key]

    def variable(self, term):
        return self.nodes[term][0].startswith("?")

    def reachable(self, roots):
        seen = set()
        stack = list(roots)
        while stack:
            term = stack.pop()
            if term not in seen:
                seen.add(term)
                stack.extend(self.nodes[term][1])
        return seen


@dataclass
class Equation:
    line: int
    left: int
    right: int
    positions: dict


def parse(source):
    arena = Arena()
    equations = []
    for line, raw in enumerate(source.splitlines(), 1):
        code = raw.split("#", 1)[0]
        tokens = [(m[0], m.start() + 1) for m in TOKEN.finditer(code) if not m[0].isspace()]
        if not tokens:
            continue
        tokens.append(("<end>", len(code) + 1))
        i = 0
        positions = {}

        def fail(message):
            raise InputError(f"line {line}, column {tokens[i][1]}: {message}")

        def consume(expected):
            nonlocal i
            if tokens[i][0] != expected:
                fail(f"expected {expected!r}, found {tokens[i][0]!r}")
            i += 1

        def term(side, path):
            nonlocal i
            if len(path) > 128:
                fail("term nesting exceeds 128")
            name, column = tokens[i]
            if not NAME.fullmatch(name):
                fail(f"expected term, found {name!r}")
            positions[side, path] = column
            i += 1
            children = []
            if tokens[i][0] == "(":
                if name.startswith("?"):
                    fail("a variable cannot have arguments")
                i += 1
                if tokens[i][0] != ")":
                    children.append(term(side, path + (1,)))
                    while tokens[i][0] == ",":
                        i += 1
                        children.append(term(side, path + (len(children) + 1,)))
                consume(")")
            return arena.make(name, children)

        left = term("left", ())
        consume("=")
        right = term("right", ())
        consume("<end>")
        equations.append(Equation(line, left, right, positions))
    return arena, equations
