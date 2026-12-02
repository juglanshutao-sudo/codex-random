"""A small non-executable A1 formula language."""
import math
import operator
import re
from statistics import mean
from dataclasses import dataclass

NUMBER = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?"
ADDRESS = re.compile(r"([A-Z]{1,3})([1-9][0-9]{0,6})", re.ASCII)
TOKEN = re.compile(rf"\s+|{NUMBER}|[A-Za-z][A-Za-z0-9]*|[-+*/(),:]|.", re.DOTALL)
FUNCTIONS = {"SUM", "AVERAGE", "MIN", "MAX", "COUNT"}
BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}


def coordinates(name):
    if not isinstance(name, str) or not name.isascii():
        raise ValueError(f"invalid A1 address {name!r}")
    match = ADDRESS.fullmatch(name.upper())
    if match:
        col = 0
        for letter in match[1]:
            col = col * 26 + ord(letter) - 64
        row = int(match[2])
        if col <= 16384 and row <= 1048576:
            return row, col
    raise ValueError(f"invalid A1 address {name!r}")


def address(row, col):
    if not (1 <= row <= 1048576 and 1 <= col <= 16384):
        raise ValueError("address exceeds XFD1048576")
    letters = ""
    while col:
        col, digit = divmod(col - 1, 26)
        letters = chr(65 + digit) + letters
    return letters + str(row)


@dataclass(frozen=True)
class Fault:
    code: str
    message: str
    via: str = ""
    members: tuple = ()
    cycle: tuple = ()


class Calculation(Exception):
    def __init__(self, code, message, via=""):
        self.fault = Fault(code, message, via)
        super().__init__(message)


class Parser:
    def __init__(self, source):
        if len(source) > 8192:
            raise ValueError("formula exceeds 8192 characters")
        self.tokens = [(m.group().upper(), m.start()+2) for m in TOKEN.finditer(source) if not m.group().isspace()]
        if len(self.tokens) > 200:
            raise ValueError("formula exceeds 200 tokens")
        self.tokens.append(("", len(source)+2))
        self.i = 0
        self.refs = set()
        self.expanded = 0

    def token(self):
        return self.tokens[self.i][0]

    def take(self):
        token = self.token()
        if token:
            self.i += 1
        return token

    def fail(self, message):
        raise ValueError(f"{message} at character {self.tokens[self.i][1]}")

    def expect(self, value):
        if self.token() != value:
            self.fail(f"expected {value!r}")
        self.take()

    def parse(self):
        tree = self.expr()
        self.expect("")
        return tree, self.refs

    def expr(self, minimum=0):
        token = self.token()
        if token in ("+", "-"):
            self.take()
            left = ("sign", token, self.expr(3))
        elif token == "(":
            self.take()
            left = self.expr()
            self.expect(")")
        elif re.fullmatch(NUMBER, token):
            self.take()
            left = ("literal", float(token))
        elif token in FUNCTIONS:
            self.take()
            self.expect("(")
            args = [self.argument()]
            while self.token() == ",":
                self.take()
                args.append(self.argument())
            self.expect(")")
            left = ("call", token, args)
        elif ADDRESS.fullmatch(token):
            coordinates(token)
            self.refs.add(self.take())
            left = ("ref", token)
        else:
            self.fail("expected a number, A1 address or aggregate")
        precedence = {"+":1, "-":1, "*":2, "/":2}
        while self.token() in precedence and precedence[self.token()] >= minimum:
            op = self.take()
            left = ("op", op, left, self.expr(precedence[op]+1))
        return left

    def argument(self):
        start = self.token()
        if not ADDRESS.fullmatch(start) or self.tokens[self.i+1][0] != ":":
            return self.expr()
        self.take()
        self.take()
        end = self.token()
        if not ADDRESS.fullmatch(end):
            self.fail("expected a range endpoint")
        self.take()
        r1, c1 = coordinates(start)
        r2, c2 = coordinates(end)
        lo, hi = sorted((r1,r2))
        left, right = sorted((c1,c2))
        self.expanded += (hi-lo+1) * (right-left+1)
        if self.expanded > 10000:
            self.fail("range arguments exceed 10000 positions per formula")
        cells = tuple(address(r,c) for r in range(lo,hi+1) for c in range(left,right+1))
        self.refs.update(cells)
        return ("range", cells)


def compile_source(source):
    if isinstance(source, str) and source.startswith("="):
        try:
            return Parser(source[1:]).parse()
        except ValueError as error:
            return ("literal", Fault("#PARSE!", str(error))), set()
    return ("literal", source), set()


def checked(value):
    if isinstance(value, (int,float)) and not math.isfinite(value):
        raise Calculation("#NUM!", "numeric result is outside binary64 range")
    return value


def numeric(value):
    if value is None:
        return 0.0
    if isinstance(value, str):
        raise Calculation("#VALUE!", "arithmetic operand contains text")
    return float(value)


def evaluate(tree, lookup):
    kind, *args = tree
    if kind == "literal":
        return checked(args[0])
    if kind == "ref":
        return lookup(args[0])
    if kind == "sign":
        val = numeric(evaluate(args[1], lookup))
        return val if args[0] == "+" else -val
    if kind == "op":
        op, a, b = args
        left = numeric(evaluate(a, lookup))
        right = numeric(evaluate(b, lookup))
        if op == "/" and right == 0:
            raise Calculation("#DIV/0!", "division by zero")
        return checked(BINARY[op](left, right))
    func, nodes = args
    values = []
    for node in nodes:
        sequence = (lookup(cell) for cell in node[1]) if node[0] == "range" else (evaluate(node, lookup),)
        values.extend(v for v in sequence if isinstance(v, (int,float)))
    if func == "COUNT":
        return len(values)
    if func == "AVERAGE":
        if not values:
            raise Calculation("#DIV/0!", "AVERAGE has no numeric values")
        # mean accumulates finite inputs as exact ratios before one final rounding.
        return float(mean(values))
    if func == "SUM":
        return checked(sum(values, 0.0))
    return (min if func == "MIN" else max)(values, default=0.0)
