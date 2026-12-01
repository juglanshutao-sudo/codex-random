"""Concrete syntax and character spans for Lineage expressions."""
from dataclasses import dataclass
import re


class Problem(Exception):
    def __init__(self, code, message, start, end, related=()):
        super().__init__(message)
        self.code, self.start, self.end = code, start, end
        self.related = tuple(related)


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class Expr:
    kind: str
    start: int
    end: int
    name: str = ""
    children: tuple = ()


LEX = re.compile(r"(?P<skip>\s+|\#[^\n]*)|(?P<name>[A-Za-z_][A-Za-z0-9_]*)|(?P<int>[0-9]+)|(?P<sym>->|[(),=])|(?P<bad>.)")
KEYWORDS = {"let", "in", "fun", "if", "then", "else", "true", "false"}
ATOMS = {"(", "name", "int", "true", "false"}


def tokenize(source):
    for match in LEX.finditer(source):
        kind, word = match.lastgroup, match.group()
        if kind == "skip":
            continue
        if kind == "bad":
            raise Problem("syntax", f"unexpected character {word!r}", *match.span())
        if kind == "sym" or word in KEYWORDS:
            kind = word
        yield Token(kind, word, *match.span())
    yield Token("end", "", len(source), len(source))


class Parser:
    def __init__(self, source):
        self.tokens = tokenize(source)
        self.current = next(self.tokens)

    def take(self, kind):
        token = self.current
        if token.kind != kind:
            found = repr(token.text) if token.text else "end of input"
            raise Problem("syntax", f"expected {kind}, found {found}", token.start, token.end)
        self.previous = token
        if kind != "end":
            self.current = next(self.tokens)
        return token

    def expression(self):
        token = self.current
        if token.kind == "let":
            self.take("let")
            name = self.take("name")
            self.take("=")
            value = self.expression()
            self.take("in")
            body = self.expression()
            return Expr("let", token.start, body.end, name.text, (value, body))
        if token.kind == "fun":
            self.take("fun")
            name = self.take("name")
            self.take("->")
            body = self.expression()
            return Expr("fun", token.start, body.end, name.text, (body,))
        if token.kind == "if":
            self.take("if")
            cond = self.expression()
            self.take("then")
            yes = self.expression()
            self.take("else")
            no = self.expression()
            return Expr("if", token.start, no.end, children=(cond, yes, no))
        result = self.atom()
        while self.current.kind in ATOMS:
            argument = self.atom()
            result = Expr("call", result.start, self.previous.end, children=(result, argument))
        return result

    def atom(self):
        token = self.current
        if token.kind == "(":
            self.take("(")
            left = self.expression()
            if self.current.kind == ",":
                self.take(",")
                right = self.expression()
                end = self.take(")").end
                return Expr("pair", token.start, end, children=(left, right))
            self.take(")")
            return left
        if token.kind in ATOMS:
            self.take(token.kind)
            return Expr(token.kind, token.start, token.end, token.text)
        raise Problem("syntax", "expected an expression", token.start, token.end)

    def program(self):
        root = self.expression()
        self.take("end")
        return root
