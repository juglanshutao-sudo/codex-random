"""UnitQuill source grammar and translation to sparse dimension constraints."""
import re
from dataclasses import dataclass
from fractions import Fraction

from algebra import scale, scaled_add


BASES = ("kg", "m", "s", "A", "K", "mol", "cd")
UNITS = {unit: {unit: 1} for unit in BASES}
# Columns are the seven SI base exponents, in BASES order. Scale is discarded.
DERIVED = {
    "Hz": (0, 0, -1), "N": (1, 1, -2), "Pa": (1, -1, -2),
    "J": (1, 2, -2), "W": (1, 2, -3), "C": (0, 0, 1, 1),
    "V": (1, 2, -3, -1), "ohm": (1, 2, -3, -2), "F": (-1, -2, 4, 2),
    "H": (1, 2, -2, -2), "T": (1, 0, -2, -1), "Wb": (1, 2, -2, -1),
    "S": (-1, -2, 3, 2), "rad": (), "sr": (), "L": (0, 3),
}
UNITS.update({name: {b: k for b, k in zip(BASES, powers) if k}
              for name, powers in DERIVED.items()})
for alias, source in {"g": "kg", "km": "m", "cm": "m", "mm": "m", "um": "m",
                      "ms": "s", "min": "s", "h": "s", "kPa": "Pa",
                      "kJ": "J", "mL": "L"}.items():
    UNITS[alias] = UNITS[source]

IDENT = r"[A-Za-z_][A-Za-z_0-9]*"
NUMBER = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
TOKEN = re.compile(rf"\s+|{IDENT}|{NUMBER}|\*\*|[+*/^=():?,-]")
RESERVED_FUNCTIONS = {"sqrt", "abs", "sin", "cos", "exp", "log"}
# Later additions use call syntax and remain valid identifiers in older models.
CALCULUS_FUNCTIONS = {"deriv", "integral"}
FUNCTIONS = RESERVED_FUNCTIONS | CALCULUS_FUNCTIONS
DECL = re.compile(rf"\s*var\s+({IDENT})\s*(?::\s*(.*))?$")


class ModelError(Exception):
    def __init__(self, line, col, message, source):
        super().__init__(message)
        self.line, self.col, self.source = line, col, source


@dataclass
class Constraint:
    lhs: dict
    rhs: dict
    line: int
    column: int
    source: str
    reason: str


class Parser:
    def __init__(self, segment, offset, line, source, names, constraints, units=False):
        self.line, self.source = line, source
        self.names, self.constraints, self.units = names, constraints, units
        self.tokens = []
        self.pos = 0
        pos = 0
        while pos < len(segment):
            match = TOKEN.match(segment, pos)
            if not match:
                raise ModelError(line, offset + pos + 1, "unexpected character", source)
            word = match[0]
            if not word.isspace():
                self.tokens.append((word, offset + pos + 1))
            pos = match.end()
        self.tokens.append(("", offset + len(segment) + 1))

    @property
    def word(self):
        return self.tokens[self.pos][0]

    @property
    def col(self):
        return self.tokens[self.pos][1]

    def take(self):
        word = self.word
        self.pos += 1
        return word

    def fail(self, message, column=None):
        raise ModelError(self.line, column or self.col, message, self.source)

    def expect(self, word):
        if self.word != word:
            self.fail(f"expected {word!r}, found {self.word or 'end of line'!r}")
        return self.take()

    def finish(self):
        if self.word:
            self.fail(f"unexpected token {self.word!r}")

    def require_equal(self, left, right, column, reason):
        self.constraints.append(Constraint(scaled_add(left, right, -1), {},
                                           self.line, column, self.source, reason))

    def expression(self):
        left = self.product()
        while self.word in ("+", "-") and not self.units:
            column = self.col
            op = self.take()
            right = self.product()
            self.require_equal(left, right, column, f"operands of {op}")
        return left

    def product(self):
        left = self.factor()
        while self.word in ("*", "/"):
            op = self.take()
            right = self.factor()
            left = scaled_add(left, right, 1 if op == "*" else -1)
        return left

    def factor(self):
        if not self.units:
            while self.word in ("+", "-"):
                self.take()
        value = self.atom()
        if self.word in ("^", "**"):
            self.take()
            value = scale(value, self.exponent())
        return value

    def exponent(self):
        paren = self.word == "("
        if paren:
            self.take()
        sign = self.take() if self.word in ("+", "-") else "+"
        if not re.fullmatch(r"[0-9]{1,6}", self.word):
            self.fail("expected an integer exponent (1–6 digits) or a fraction such as ^(1/2)")
        num = int(sign + self.take())
        den = 1
        if paren and self.word == "/":
            self.take()
            if not re.fullmatch(r"[0-9]{1,6}", self.word) or int(self.word) == 0:
                self.fail("expected a positive denominator (1–6 digits)")
            den = int(self.take())
        if paren:
            self.expect(")")
        return Fraction(num, den)

    def atom(self):
        word, column = self.word, self.col
        if word == "(":
            self.take()
            term = self.expression()
            self.expect(")")
            return term
        if re.fullmatch(NUMBER, word):
            if self.units and word != "1":
                self.fail("use 1 for a dimensionless declaration")
            self.take()
            return {}
        if not re.fullmatch(IDENT, word):
            self.fail("expected a unit expression" if self.units else "expected a model expression")
        self.take()
        if self.units:
            if word not in UNITS:
                self.fail(f"unknown unit {word!r} (see --units)", column)
            return dict(UNITS[word])
        if self.word == "(":
            if word not in FUNCTIONS:
                self.fail(f"unknown function {word!r}", column)
            self.take()
            arg = self.expression()
            if word in CALCULUS_FUNCTIONS:
                self.expect(",")
                coordinate = self.expression()
                self.expect(")")
                return scaled_add(arg, coordinate, -1 if word == "deriv" else 1)
            self.expect(")")
            if word == "sqrt":
                return scale(arg, Fraction(1, 2))
            if word == "abs":
                return arg
            self.require_equal(arg, {}, column, f"dimensionless argument of {word}")
            return {}
        if word not in self.names:
            self.fail(f"undeclared variable {word!r} (declare it with var)", column)
        return {word: 1}


def compile_model(source):
    names, statements, constraints = {}, [], []
    for line, raw in enumerate(source.splitlines(), 1):
        segment = raw.split("#", 1)[0].rstrip()
        if not segment.strip():
            continue
        column = len(segment) - len(segment.lstrip()) + 1
        declaration = None
        if re.match(r"\s*var\b", segment):
            declaration = DECL.fullmatch(segment)
            if not declaration:
                raise ModelError(line, column, "expected var NAME or var NAME: UNIT", raw)
            name = declaration[1]
            if name == "var" or name in RESERVED_FUNCTIONS:
                raise ModelError(line, declaration.start(1)+1, f"reserved name {name!r}", raw)
            if name in names:
                raise ModelError(line, declaration.start(1)+1,
                                 f"{name!r} already declared on line {names[name]}", raw)
            names[name] = line
        statements.append((line, raw, segment, declaration))
    if not statements:
        raise ModelError(1, 1, "empty model", "")
    for line, raw, segment, decl in statements:
        try:
            if decl:
                if decl[2] is None or decl[2].strip() == "?":
                    continue
                parser = Parser(decl[2], decl.start(2), line, raw, names, constraints, units=True)
                rhs = parser.expression()
                parser.finish()
                constraints.append(Constraint({decl[1]: 1}, rhs, line, decl.start(1)+1, raw, "declared dimension"))
            else:
                parser = Parser(segment, 0, line, raw, names, constraints)
                left = parser.expression()
                column = parser.col
                parser.expect("=")
                right = parser.expression()
                parser.finish()
                parser.require_equal(left, right, column, "equation")
        except RecursionError:
            raise ModelError(line, parser.col, "expression nesting is too deep", raw) from None
    return list(names), constraints
