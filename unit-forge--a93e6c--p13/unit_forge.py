#!/usr/bin/env python3
"""Execute a Unit Forge program, with exact unit-checked arithmetic."""
import argparse
from dataclasses import dataclass
from decimal import Decimal, localcontext
from difflib import get_close_matches
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

from quantities import Fault, Quantity, TEMP, UNITS, Unit, ZERO, calculate, dimension

LEX = re.compile(r"(?P<space>[ \t]+)|(?P<num>(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)|(?P<name>[a-zA-Z_][a-zA-Z_0-9]*)|(?P<op>->|==|[+*/^()=\[\]-])|(?P<comment>\#.*)|(?P<bad>.)")
PRECEDENCE = {"+": 10, "-": 10, "*": 20, "/": 20, "^": 40}


@dataclass(frozen=True)
class Token:
    text: str
    start: int
    end: int
    kind: str


class Diagnostic(Exception):
    def __init__(self, token, code, message):
        super().__init__(message)
        self.token = token
        self.code = code
        self.line = 1
        self.source = ""

    def record(self):
        return {"code": self.code, "message": str(self), "line": self.line,
                "column": self.token.start + 1, "end_column": self.token.end + 1}

    def render(self, name):
        start = len(self.source[:self.token.start].expandtabs(4))
        end = len(self.source[:self.token.end].expandtabs(4))
        return (f"{name}:{self.line}:{self.token.start + 1}: {self.code}: {self}\n"
                f"  {self.source.expandtabs(4)}\n  {' ' * start}{'^' * max(1, end - start)}")


def checked(token, fn, *args):
    try:
        return fn(*args)
    except Fault as exc:
        raise Diagnostic(token, exc.code, str(exc)) from None


def tokens(line):
    for match in LEX.finditer(line):
        kind = match.lastgroup
        tok = Token(match.group(), match.start(), match.end(), kind)
        if kind == "bad":
            raise Diagnostic(tok, "E_TOKEN", f"unexpected character {tok.text!r}")
        if kind == "comment":
            yield Token("", match.start(), match.start(), "end")
            return
        if kind != "space":
            yield tok
    yield Token("", len(line), len(line), "end")


def unknown(tok, group, names):
    near = get_close_matches(tok.text, names, n=1, cutoff=0.6)
    hint = f"; did you mean {near[0]!r}?" if near else ""
    raise Diagnostic(tok, "E_NAME", f"unknown {group} {tok.text!r}{hint}")


def quantity_number(token):
    spelling = token.text.lower()
    mantissa, _, exponent = spelling.partition("e")
    magnitude = exponent.lstrip("+-").lstrip("0") or "0"
    if len(mantissa) > 250 or len(magnitude) > 3 or int(magnitude) > 300:
        raise Diagnostic(token, "E_LIMIT", "numeric literal exceeds 250 characters or exponent magnitude 300")
    sign = "-" if exponent.startswith("-") else "+"
    return Fraction(mantissa + "e" + sign + magnitude)


def digits(n):
    with localcontext() as ctx:
        ctx.prec = 12
        x = Decimal(n.numerator) / Decimal(n.denominator)
        x = x.normalize()
        return format(x, "f") if -5 <= x.adjusted() < 12 else str(x)


class Line:
    def __init__(self, source, variables):
        self.source = source
        self.items = list(tokens(source))
        self.i = 0
        self.variables = variables

    @property
    def here(self):
        return self.items[self.i]

    def take(self):
        tok = self.here
        if tok.kind != "end":
            self.i += 1
        return tok

    def expect(self, text):
        if self.here.text != text:
            raise Diagnostic(self.here, "E_SYNTAX", f"expected {text!r}, found {self.here.text or 'end of line'!r}")
        return self.take()

    def unit_factor(self):
        tok = self.take()
        if tok.text == "(":
            u = self.unit_product()
            self.expect(")")
        elif tok.text in UNITS:
            u = UNITS[tok.text]
        elif tok.kind == "name":
            unknown(tok, "unit", UNITS)
        else:
            raise Diagnostic(tok, "E_SYNTAX", "expected a unit name, 1 or '('")
        if self.here.text == "^":
            power = self.take()
            negative = self.here.text == "-"
            if self.here.text in ("+", "-"):
                self.take()
            number = self.take()
            if not re.fullmatch(r"[0-9]{1,2}", number.text) or int(number.text) > 32:
                raise Diagnostic(number, "E_EXP", "unit exponents must be integers from -32 to 32")
            if u.point:
                raise Diagnostic(power, "E_AFFINE", "use dK, dC or dF in a compound unit")
            q = checked(power, calculate, "^", Quantity(u.scale, u.dims),
                        Quantity(Fraction(int(number.text) * (-1 if negative else 1))))
            u = Unit(q.n, q.dims)
        return u

    def unit_product(self):
        u = self.unit_factor()
        while self.here.text in ("*", "/"):
            op = self.take()
            v = self.unit_factor()
            if u.point or v.point:
                raise Diagnostic(op, "E_AFFINE", "use dK, dC or dF in a compound unit")
            q = checked(op, calculate, op.text, Quantity(u.scale, u.dims), Quantity(v.scale, v.dims))
            u = Unit(q.n, q.dims)
        return u

    def unit_spec(self):
        start = self.expect("[")
        u = self.unit_product()
        end = self.expect("]")
        return u, Token(self.source[start.end:end.start].strip(), start.start, end.end, "unit")

    def atom(self):
        tok = self.take()
        if tok.text in ("-", "+"):
            q = self.expression(30)
            if tok.text == "+":
                return q
            if q.point:
                raise Diagnostic(tok, "E_AFFINE", "cannot negate a temperature point; place the sign inside its constructor")
            return Quantity(-q.n, q.dims)
        if tok.text == "(":
            q = self.expression()
            self.expect(")")
            return q
        if tok.kind == "num":
            n = quantity_number(tok)
            if self.here.text != "[":
                return Quantity(n)
            u, span = self.unit_spec()
            if u.point:
                raise Diagnostic(span, "E_AFFINE", f"use a temperature constructor, for example {span.text}({tok.text})")
            return checked(span, u.value, n)
        if tok.kind == "name":
            if tok.text in UNITS and UNITS[tok.text].point:
                self.expect("(")
                q = self.expression()
                self.expect(")")
                if q.dims != ZERO:
                    raise Diagnostic(tok, "E_DIM", "a temperature coordinate must be dimensionless")
                return checked(tok, UNITS[tok.text].value, q.n)
            if tok.text not in self.variables:
                unknown(tok, "variable", self.variables)
            return self.variables[tok.text]
        raise Diagnostic(tok, "E_SYNTAX", "expected a number, variable, temperature constructor or '('")

    def expression(self, minimum=0):
        left = self.atom()
        while PRECEDENCE.get(self.here.text, -1) >= minimum:
            op = self.take()
            right = self.expression(PRECEDENCE[op.text] + (op.text != "^"))
            left = checked(op, calculate, op.text, left, right)
        return left

    def statement(self):
        if self.here.kind == "end":
            return
        cmd = self.take()
        if cmd.text == "let":
            name = self.take()
            if name.kind != "name" or name.text in ("let", "show", "K", "degC", "degF"):
                raise Diagnostic(name, "E_BIND", "expected a non-reserved variable name")
            if name.text in self.variables:
                raise Diagnostic(name, "E_BIND", f"variable {name.text!r} is already defined")
            self.expect("=")
            q = self.expression()
            self.expect("")
            self.variables[name.text] = q
            return
        if cmd.text == "assert":
            left = self.expression()
            operator = self.expect("==")
            right = self.expression()
            self.expect("")
            if left.dims != right.dims:
                raise Diagnostic(operator, "E_DIM", f"cannot compare {left.kind()} with {right.kind()}")
            if left.point != right.point:
                raise Diagnostic(operator, "E_AFFINE", f"cannot compare {left.kind()} with {right.kind()}")
            if left.n != right.n:
                raise Diagnostic(operator, "E_ASSERT", f"unequal canonical values: {left.n} and {right.n}")
            return
        if cmd.text != "show":
            raise Diagnostic(cmd, "E_SYNTAX", "begin a statement with 'let', 'assert' or 'show'")
        start = self.here.start
        q = self.expression()
        label = self.source[start:self.items[self.i - 1].end]
        if self.here.text == "->":
            self.take()
            u, span = self.unit_spec()
            n = checked(span, u.read, q)
            symbol = span.text
        else:
            n = q.n
            symbol = "K" if q.point else dimension(q.dims)
        self.expect("")
        return {"expression": label, "value": digits(n), "exact": str(n), "unit": symbol,
                "kind": "point" if q.point else "interval" if q.dims == TEMP else "linear"}


def run(source):
    rows, variables = [], {}
    for lineno, source_line in enumerate(source.splitlines(), 1):
        try:
            parser = Line(source_line, variables)
            try:
                result = parser.statement()
            except RecursionError:
                raise Diagnostic(parser.here, "E_LIMIT", "expression nesting exceeds interpreter limit") from None
        except Diagnostic as exc:
            exc.line, exc.source = lineno, source_line
            raise
        if result:
            rows.append({"line": lineno, **result})
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", nargs="?", default="-", help="UTF-8 program path; '-' reads stdin")
    cli.add_argument("--json", action="store_true", help="emit exact output or a structured diagnostic")
    args = cli.parse_args()
    try:
        source = sys.stdin.buffer.read().decode("utf-8") if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        rows = run(source)
    except Diagnostic as exc:
        msg = json.dumps({"error": exc.record()}, ensure_ascii=False) if args.json else exc.render(args.file)
        print(msg, file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as exc:
        print(f"{args.file}: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        for row in rows:
            print(f"{row['expression']} = {row['value']} [{row['unit']}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
