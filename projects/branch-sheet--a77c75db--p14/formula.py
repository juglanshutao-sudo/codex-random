"""Small arithmetic and lazy IF language. A formula asks its caller for cell values."""
import math
import operator
import re
from dataclasses import dataclass

ADDRESS = re.compile(r"[A-Z]+[1-9][0-9]*", re.ASCII)
TOKEN = re.compile(
    r"\s*(?:(?P<num>(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)"
    r"|(?P<name>[A-Za-z]+[0-9]*)|(?P<op><=|>=|<>|[=<>+*/(),-]))"
)
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv,
       "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
       "=": operator.eq, "<>": operator.ne}
PRIORITY = {symbol: (3 if symbol in ("*", "/") else 2 if symbol in ("+", "-") else 1)
            for symbol in OPS}


def address(name):
    if not isinstance(name, str) or not name.isascii() or not ADDRESS.fullmatch(name.upper()):
        raise ValueError(f"invalid cell address {name!r}")
    return name.upper()


@dataclass(frozen=True)
class Fault:
    error: str
    cell: str = ""
    cycle: tuple = ()

    def json(self):
        result = {"error": self.error}
        if self.cell:
            result["cell"] = self.cell
        if self.cycle:
            result["cycle"] = list(self.cycle)
        return result


def number(value):
    try:
        numeric = float(value)
    except (ValueError, OverflowError):
        raise ValueError("numeric literal outside binary64 range") from None
    if not math.isfinite(numeric):
        raise ValueError("numeric literal outside binary64 range")
    return numeric


class Parser:
    def __init__(self, source):
        if len(source) > 4096:
            raise ValueError("formula exceeds 4096 characters")
        source = source.rstrip()
        self.tokens = []
        pos = 0
        while pos < len(source):
            match = TOKEN.match(source, pos)
            if not match:
                raise ValueError(f"unexpected character near {source[pos:pos+12]!r}")
            self.tokens.append((match.lastgroup, match.group(match.lastgroup).upper()))
            pos = match.end()
        if len(self.tokens) > 220:
            raise ValueError("formula exceeds 220 tokens")
        self.tokens.append(("end", "<END>"))
        self.pos = 0

    def take(self, expected):
        actual = self.tokens[self.pos][1]
        if actual != expected:
            raise ValueError(f"expected {expected!r}, found {actual!r}")
        self.pos += 1

    def expression(self, minimum=1):
        kind, token = self.tokens[self.pos]
        self.pos += 1
        if kind == "num":
            left = ("number", number(token))
        elif token in ("+", "-"):
            left = ("unary", token, self.expression(4))
        elif token == "(":
            left = self.expression()
            self.take(")")
        elif token == "IF":
            self.take("(")
            guard = self.expression()
            self.take(",")
            when_true = self.expression()
            self.take(",")
            when_false = self.expression()
            self.take(")")
            left = ("if", guard, when_true, when_false)
        elif kind == "name":
            left = ("ref", address(token))
        else:
            raise ValueError(f"expected a number, reference or IF, found {token!r}")
        while PRIORITY.get(self.tokens[self.pos][1], 0) >= minimum:
            op = self.tokens[self.pos][1]
            self.pos += 1
            right = self.expression(PRIORITY[op] + 1)
            left = ("binary", op, left, right)
        return left


def compile_cell(raw):
    if type(raw) in (float, int):
        return ("number", number(raw))
    if not isinstance(raw, str) or not raw.startswith("="):
        raise ValueError("use a JSON number or a formula beginning with '='")
    parser = Parser(raw[1:])
    expr = parser.expression()
    parser.take("<END>")
    return expr


def evaluate(expr, choices):
    """Yield each requested address. Incoming values are finite numbers or Fault."""
    kind = expr[0]
    if kind == "number":
        return expr[1]
    if kind == "ref":
        return (yield expr[1])
    if kind == "if":
        guard = yield from evaluate(expr[1], choices)
        if isinstance(guard, Fault):
            return guard
        choices.append(bool(guard))
        return (yield from evaluate(expr[2] if guard else expr[3], choices))
    left = yield from evaluate(expr[2], choices)
    if isinstance(left, Fault):
        return left
    if kind == "unary":
        return -left if expr[1] == "-" else left
    right = yield from evaluate(expr[3], choices)
    if isinstance(right, Fault):
        return right
    if expr[1] == "/" and right == 0:
        return Fault("#DIV/0!")
    result = float(OPS[expr[1]](left, right))
    return result if math.isfinite(result) else Fault("#NUM!")
