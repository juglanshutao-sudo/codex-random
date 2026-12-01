"""Parse and interpret the integer grammar of GNU gettext (64-bit unsigned long)."""
from dataclasses import dataclass
import re

MAX_N = (1 << 64) - 1
COMPARISONS = {"==", "!=", "<", "<=", ">", ">="}
PRECEDENCE = {op: level for level, operators in enumerate(
    [("||",), ("&&",), ("==", "!="), ("<", ">", "<=", ">="),
     ("+", "-"), ("*", "/", "%")], 1) for op in operators}
TOKEN = re.compile(r"\s+|[0-9]+|n|\|\||&&|==|!=|<=|>=|[!<>+*/%?:()-]")


class RuleError(ValueError):
    pass


@dataclass(frozen=True)
class Node:
    op: str
    args: tuple = ()


class Parser:
    def __init__(self, source):
        if len(source) > 2048:
            raise RuleError("expression exceeds 2048 characters")
        self.tokens = []
        pos = 0
        while pos < len(source):
            match = TOKEN.match(source, pos)
            if not match:
                raise RuleError(f"unexpected character at column {pos + 1}")
            if not match[0].isspace():
                self.tokens.append((match[0], pos + 1))
            pos = match.end()
        if len(self.tokens) > 256:
            raise RuleError("expression exceeds 256 tokens")
        self.tokens.append(("", len(source) + 1))
        self.i = 0

    def token(self):
        return self.tokens[self.i][0]

    def expect(self, token):
        if self.token() != token:
            raise RuleError(f"expected {token or 'end of expression'} at column {self.tokens[self.i][1]}")
        self.i += 1

    def parse(self):
        tree = self.expression(0)
        self.expect("")
        return tree

    def expression(self, minimum):
        token, column = self.tokens[self.i]
        if token == "!":
            self.i += 1
            left = Node("!", (self.expression(7),))
        elif token == "(":
            self.i += 1
            left = self.expression(0)
            self.expect(")")
        elif token == "n":
            self.i += 1
            left = Node("n")
        elif token and token[0].isdigit():
            self.i += 1
            value = int(token)
            if value > MAX_N:
                raise RuleError(f"constant out of uint64 range at column {column}")
            left = Node("const", (value,))
        else:
            raise RuleError(f"expected n, decimal integer, ! or ( at column {column}")

        while self.token() in PRECEDENCE and PRECEDENCE[self.token()] >= minimum:
            op = self.token()
            self.i += 1
            right = self.expression(PRECEDENCE[op] + 1)
            left = Node(op, (left, right))
        if minimum == 0 and self.token() == "?":
            self.i += 1
            yes = self.expression(0)
            self.expect(":")
            left = Node("?", (left, yes, self.expression(0)))
        return left


def value(node, n):
    op, args = node.op, node.args
    if op == "const":
        return args[0]
    if op == "n":
        return n
    first = value(args[0], n)
    if op == "!":
        return int(not first)
    if op == "?":
        return value(args[1] if first else args[2], n)
    if op == "&&":
        return int(bool(first) and bool(value(args[1], n)))
    if op == "||":
        return int(bool(first) or bool(value(args[1], n)))
    second = value(args[1], n)
    if op == "+": return (first + second) & MAX_N
    if op == "-": return (first - second) & MAX_N
    if op == "*": return (first * second) & MAX_N
    if op == "<": return int(first < second)
    if op == "<=": return int(first <= second)
    if op == ">": return int(first > second)
    if op == ">=": return int(first >= second)
    if op == "==": return int(first == second)
    if op == "!=": return int(first != second)
    if second == 0:
        raise RuleError("division by zero" if op == "/" else "modulo by zero")
    if op == "/": return first // second
    if op == "%": return first % second
    raise AssertionError(op)
