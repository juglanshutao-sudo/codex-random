"""Parser for the function-free positive Clause Kiln dialect."""
import json
import re
from dataclasses import dataclass, field


class ProgramError(ValueError):
    pass


@dataclass(frozen=True)
class Term:
    value: str
    variable: bool


@dataclass(frozen=True)
class Atom:
    name: str
    terms: tuple

    def variables(self):
        return tuple(dict.fromkeys(t.value for t in self.terms if t.variable))

    def ground(self, binding):
        return (self.name, tuple(binding[t.value] if t.variable else t.value
                                 for t in self.terms))


@dataclass(frozen=True)
class Rule:
    head: Atom
    body: tuple
    line: int


@dataclass
class Program:
    arities: dict = field(default_factory=dict)
    facts: dict = field(default_factory=dict)
    rules: list = field(default_factory=list)
    queries: list = field(default_factory=list)


TOKEN = re.compile(r'(?P<skip>\s+|\#[^\n]*)|(?P<op>:-|\?-|[(),.])|'
                   r'(?P<name>[A-Za-z][A-Za-z0-9_]*)|(?P<string>"(?:[^"\\\n]|\\.)*")')
BARE = re.compile(r'[a-z][A-Za-z0-9_]*\Z')


def literal(value):
    return value if BARE.fullmatch(value) else json.dumps(value, ensure_ascii=False)


def show_atom(atom):
    args = [t.value if t.variable else literal(t.value) for t in atom.terms]
    return f"{atom.name}({', '.join(args)})"


def show_fact(fact):
    return f"{fact[0]}({', '.join(map(literal, fact[1]))})"


def tokenize(source):
    pos, line, col = 0, 1, 1
    while pos < len(source):
        match = TOKEN.match(source, pos)
        if not match:
            raise ProgramError(f"{line}:{col}: unrecognized token {source[pos]!r}")
        raw = match.group()
        if match.lastgroup != "skip":
            yield raw, line, col
        if "\n" in raw:
            line += raw.count("\n")
            col = len(raw.rsplit("\n", 1)[1]) + 1
        else:
            col += len(raw)
        pos = match.end()
    yield "", line, col


class Parser:
    def __init__(self, source):
        self.tokens = tokenize(source)
        self.current = next(self.tokens)

    def fail(self, message):
        _, line, col = self.current
        raise ProgramError(f"{line}:{col}: {message}")

    def take(self):
        raw = self.current[0]
        self.current = next(self.tokens)
        return raw

    def accept(self, raw):
        if self.current[0] == raw:
            self.take()
            return True
        return False

    def expect(self, raw):
        if not self.accept(raw):
            self.fail(f"expected {raw!r}, got {self.current[0] or 'end of file'!r}")

    def term(self):
        raw = self.current[0]
        if raw.startswith('"'):
            try:
                value = json.loads(raw)
                value.encode("utf-8")
            except (ValueError, UnicodeError):
                self.fail("invalid JSON string or Unicode scalar")
            self.take()
            return Term(value, False)
        if raw and raw[0].isalpha():
            self.take()
            return Term(raw, raw[0].isupper())
        self.fail("expected variable or string constant")

    def atom(self):
        if not BARE.fullmatch(self.current[0]):
            self.fail("expected lowercase predicate name")
        name = self.take()
        self.expect("(")
        args = []
        if not self.accept(")"):
            args.append(self.term())
            while self.accept(","):
                args.append(self.term())
            self.expect(")")
        return Atom(name, tuple(args))

    def program(self):
        result = Program()
        while self.current[0]:
            _, line, col = self.current
            is_query = self.accept("?-")
            head = self.atom()
            body = []
            if not is_query and self.accept(":-"):
                body.append(self.atom())
                while self.accept(","):
                    body.append(self.atom())
            self.expect(".")
            for atom in (head, *body):
                arity = result.arities.setdefault(atom.name, len(atom.terms))
                if arity != len(atom.terms):
                    raise ProgramError(f"{line}:{col}: inconsistent arity for {atom.name}")
            if is_query:
                result.queries.append(head)
            elif body:
                unsafe = set(head.variables()).difference(*(x.variables() for x in body))
                if unsafe:
                    raise ProgramError(f"{line}:{col}: unbound head variables {sorted(unsafe)}")
                result.rules.append(Rule(head, tuple(body), line))
            elif head.variables():
                raise ProgramError(f"{line}:{col}: facts must be ground")
            else:
                result.facts.setdefault(head.ground({}), line)
        return result


def cli_atom(source, program):
    parser = Parser(source)
    result = parser.atom()
    if parser.current[0]:
        parser.fail("expected end of atom")
    if result.name not in program.arities:
        raise ProgramError(f"unknown predicate {result.name}")
    if len(result.terms) != program.arities[result.name]:
        raise ProgramError(f"inconsistent arity for {result.name}")
    return result
