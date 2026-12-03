"""Parser, type checker and two-phase causal scheduler for a base-clock Lustre subset."""
from dataclasses import dataclass
import re


class Diagnostic(ValueError):
    pass


@dataclass(frozen=True)
class Token:
    text: str
    line: int
    col: int

    @property
    def at(self):
        return f"{self.line}:{self.col}"


@dataclass(frozen=True)
class Expr:
    op: str
    token: Token
    args: tuple = ()


@dataclass
class Node:
    name: str
    inputs: dict
    outputs: dict
    locals: dict
    equations: dict
    order: dict
    registers: list
    source: str


LEX = re.compile(r"--[^\n]*|[ \t\r\n]+|->|<=|>=|<>|[A-Za-z_][A-Za-z0-9_]*|[0-9]+|[(),:;.+*<>=-]|.", re.S)
RESERVED = set("node returns var let tel int bool if then else and or not pre true false".split())
PREC = {"->": 1, "or": 2, "and": 3, "=": 4, "<>": 4, ">": 4, "<": 4,
        ">=": 4, "<=": 4, "+": 5, "-": 5, "*": 6}


def tokens(source):
    line = col = 1
    for match in LEX.finditer(source):
        value = match.group()
        if not value.isspace() and not value.startswith("--"):
            yield Token(value, line, col)
        if "\n" in value:
            line += value.count("\n")
            col = len(value.rsplit("\n", 1)[1]) + 1
        else:
            col += len(value)
    yield Token("<end>", line, col)


def fail(token, message):
    raise Diagnostic(f"{token.at}: {message}")


class Parser:
    def __init__(self, source):
        self.source = source
        self.stream = iter(tokens(source))
        self.t = next(self.stream)
        self.types = {}

    def take(self, expected=None):
        t = self.t
        if expected is not None and t.text != expected:
            fail(t, f"expected {expected!r}, found {t.text!r}")
        if t.text != "<end>":
            self.t = next(self.stream)
        return t

    def ident(self):
        t = self.t
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", t.text) or t.text in RESERVED:
            fail(t, f"expected stream name, found {t.text!r}")
        return self.take()

    def declarations(self, end):
        group = {}
        while self.t.text != end:
            names = [self.ident()]
            while self.t.text == ",":
                self.take()
                names.append(self.ident())
            self.take(":")
            kind = self.t
            if self.take().text not in ("int", "bool"):
                fail(kind, "expected int or bool")
            for name in names:
                if name.text in self.types:
                    fail(name, f"duplicate stream {name.text}")
                group[name.text] = self.types[name.text] = kind.text
            if self.t.text == ";":
                self.take()
            elif self.t.text != end:
                fail(self.t, f"expected ';' or {end!r}")
        return group

    def expression(self, minimum=1):
        t = self.t
        if t.text == "(":
            self.take()
            left = self.expression()
            self.take(")")
        elif t.text == "if":
            self.take()
            cond = self.expression()
            self.take("then")
            yes = self.expression()
            self.take("else")
            left = Expr("if", t, (cond, yes, self.expression()))
        elif t.text in ("not", "-", "pre"):
            self.take()
            left = Expr("neg" if t.text == "-" else t.text, t, (self.expression(7),))
        elif t.text in ("true", "false") or t.text.isascii() and t.text.isdecimal():
            self.take()
            left = Expr("literal", t)
        else:
            left = Expr("name", self.ident())
        while PREC.get(self.t.text, 0) >= minimum:
            op = self.take()
            rank = PREC[op.text]
            right = self.expression(rank if op.text == "->" else rank + 1)
            left = Expr(op.text, op, (left, right))
        return left

    def parse(self):
        self.take("node")
        name = self.ident().text
        self.take("(")
        inputs = self.declarations(")")
        self.take(")")
        self.take("returns")
        self.take("(")
        outputs = self.declarations(")")
        self.take(")")
        self.take(";")
        local = {}
        if self.t.text == "var":
            self.take()
            local = self.declarations("let")
        self.take("let")
        eq = {}
        while self.t.text != "tel":
            key = self.ident()
            if key.text not in outputs and key.text not in local:
                fail(key, f"{key.text} is not a declared output or local")
            if key.text in eq:
                fail(key, f"second equation for {key.text}")
            self.take("=")
            eq[key.text] = self.expression()
            self.take(";")
        end = self.take("tel")
        if self.t.text == ".":
            self.take()
        self.take("<end>")
        missing = (outputs.keys() | local.keys()) - eq.keys()
        if missing:
            fail(end, "missing equation for " + ", ".join(sorted(missing)))
        registers = []
        for key, expr in eq.items():
            actual = type_of(expr, self.types, registers)
            if self.types[key] != actual:
                fail(expr.token, f"{key} requires {self.types[key]}, expression has {actual}")
        order = {phase: schedule(eq, phase) for phase in ("initial", "later")}
        return Node(name, inputs, outputs, local, eq, order, registers, self.source)


def type_of(expr, types, registers):
    op, t = expr.op, expr.token
    if op == "literal":
        return "bool" if t.text in ("true", "false") else "int"
    if op == "name":
        if t.text not in types:
            fail(t, f"undeclared stream {t.text}")
        return types[t.text]
    kinds = [type_of(child, types, registers) for child in expr.args]
    if op == "pre":
        registers.append(expr)
        return kinds[0]
    if op == "if":
        if kinds[0] == "bool" and kinds[1] == kinds[2]:
            return kinds[1]
    elif op in ("->", "=", "<>"):
        if kinds[0] == kinds[1]:
            return kinds[0] if op == "->" else "bool"
    elif op in ("and", "or", "not"):
        if all(k == "bool" for k in kinds):
            return "bool"
    elif all(k == "int" for k in kinds):
        return "bool" if op in ("<", ">", "<=", ">=") else "int"
    fail(t, f"{t.text} cannot combine " + ", ".join(kinds))


def references(expr, phase):
    if expr.op == "name":
        yield expr.token
    elif expr.op == "->":
        yield from references(expr.args[0 if phase == "initial" else 1], phase)
    elif expr.op != "pre":
        for arg in expr.args:
            yield from references(arg, phase)


def schedule(eq, phase):
    path, done, order = [], set(), []
    active = set()

    def visit(name, via):
        if name in active:
            cycle = path[path.index(name):] + [name]
            fail(via, f"{phase} instantaneous cycle: " + " reads ".join(cycle))
        if name in done:
            return
        active.add(name)
        path.append(name)
        for ref in references(eq[name], phase):
            if ref.text in eq:
                visit(ref.text, ref)
        path.pop()
        active.remove(name)
        done.add(name)
        order.append(name)

    for name in eq:
        visit(name, eq[name].token)
    return order


def compile_node(source):
    return Parser(source).parse()
