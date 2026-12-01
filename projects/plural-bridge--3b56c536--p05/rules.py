"""Exact finite certificates for a bounded subset of GNU plural expressions."""
from dataclasses import dataclass
import math
import operator
import re


class Diagnostic(ValueError):
    """The catalog or formula is outside the supported contract."""


MAX_COUNTS = 100_000
TOKEN = re.compile(r"\s*(\d+|n|==|!=|<=|>=|&&|\|\||[()?:%!<>])", re.ASCII)
COMPARE = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
           ">": operator.gt, "<=": operator.le, ">=": operator.ge}
PREC = {"||": 1, "&&": 2, "==": 3, "!=": 3, "<": 4, ">": 4,
        "<=": 4, ">=": 4, "%": 5}


class Parser:
    def __init__(self, expression):
        if len(expression) > 1000:
            raise Diagnostic("expression exceeds 1000 characters")
        self.tokens = []
        pos = 0
        while pos < len(expression):
            hit = TOKEN.match(expression, pos)
            if not hit:
                raise Diagnostic(f"unsupported syntax at {expression[pos:pos + 12]!r}")
            self.tokens.append(hit[1])
            pos = hit.end()
        if len(self.tokens) > 220:
            raise Diagnostic("expression exceeds 220 tokens")
        self.tokens.append("END")
        self.i = 0
        self.period = 1
        self.start = 0

    def take(self, expected=None):
        token = self.tokens[self.i]
        if expected is not None and token != expected:
            raise Diagnostic(f"expected {expected}, found {token}")
        if token == "END" and expected != "END":
            raise Diagnostic("unexpected end of expression")
        self.i += 1
        return token

    def parse(self, prec=0):
        token = self.take()
        if token.isdecimal():
            if len(token) > 12 or (len(token) > 1 and token[0] == "0"):
                raise Diagnostic("expected canonical decimal literal, at most 12 digits")
            left = ("const", int(token))
        elif token == "n":
            left = ("n",)
        elif token == "!":
            left = ("!", self.parse(6))
        elif token == "(":
            left = self.parse()
            self.take(")")
        else:
            raise Diagnostic(f"unexpected token {token}")
        while PREC.get(self.tokens[self.i], -1) >= prec:
            op = self.take()
            right = self.parse(PREC[op] + 1)
            left = (op, left, right)
        if prec == 0 and self.tokens[self.i] == "?":
            self.take("?")
            yes = self.parse()
            self.take(":")
            left = ("?", left, yes, self.parse())
        return left

    def certify(self, node):
        op = node[0]
        if op == "const":
            return
        if op == "n":
            raise Diagnostic("raw n requires a comparison with a literal or n % literal")
        if op == "%":
            if node[1] != ("n",) or node[2][0] != "const" or node[2][1] == 0:
                raise Diagnostic("only n % positive_literal is supported")
            self.period = math.lcm(self.period, node[2][1])
            return
        if op in COMPARE and ("n",) in node[1:]:
            other = node[1] if node[2] == ("n",) else node[2]
            if other[0] != "const":
                raise Diagnostic("raw n must be compared with a literal")
            self.start = max(self.start, other[1] + 1)
            return
        for child in node[1:]:
            self.certify(child)


def evaluate(node, n):
    op = node[0]
    if op == "n":
        return n
    if op == "const":
        return node[1]
    left = evaluate(node[1], n)
    if op == "%":
        return left % node[2][1]
    if op == "!":
        return int(not left)
    if op == "?":
        return evaluate(node[2] if left else node[3], n)
    if op == "&&":
        return int(bool(left) and bool(evaluate(node[2], n)))
    if op == "||":
        return int(bool(left) or bool(evaluate(node[2], n)))
    return int(COMPARE[op](left, evaluate(node[2], n)))


@dataclass
class Rule:
    slots: int
    expr: str
    ast: tuple
    start: int
    period: int

    @classmethod
    def read(cls, declaration):
        match = re.fullmatch(r"(?:Plural-Forms:\s*)?nplurals\s*=\s*([1-9][0-9]?)\s*;\s*plural\s*=\s*([^;\r\n]+?)\s*;?", declaration.strip(), re.I)
        if not match or int(match[1]) > 32:
            raise Diagnostic("expected nplurals=1..32; plural=EXPRESSION;")
        parser = Parser(match[2].strip())
        ast = parser.parse()
        parser.take("END")
        parser.certify(ast)
        return cls(int(match[1]), match[2].strip(), ast, parser.start, parser.period)

    def declaration(self):
        return f"nplurals={self.slots}; plural={self.expr};"


def relation(old, new):
    start = max(old.start, new.start)
    period = math.lcm(old.period, new.period)
    if start + period > MAX_COUNTS:
        raise Diagnostic(f"proof requires {start + period} counts, cap is {MAX_COUNTS}")
    witness = {}
    for n in range(start + period):
        pair = []
        for name, rule in (("old", old), ("new", new)):
            i = evaluate(rule.ast, n)
            if not 0 <= i < rule.slots:
                raise Diagnostic(f"{name} rule yields index {i} at n={n} for {rule.slots} slots")
            pair.append(i)
        witness.setdefault(tuple(pair), n)
    proof = {"domain": "all nonnegative integers", "tail_start": start, "tail_period": period,
             "enumerated_counts": start + period, "edges": [
                 {"old": a, "new": b, "least_n": n} for (a, b), n in sorted(witness.items())]}
    return proof
