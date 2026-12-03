"""A flat-term Horn grammar. Variables are local to a query or clause invocation."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Var:
    name: str
    scope: int
    anonymous: int = 0

Term = str | Var

@dataclass(frozen=True)
class Goal:
    name: str
    args: tuple[Term, ...]
    line: int
    column: int

    @property
    def key(self):
        return self.name, len(self.args)

@dataclass(frozen=True)
class Clause:
    number: int
    head: Goal
    body: tuple[Goal, ...]

class SyntaxIssue(ValueError):
    pass

TOKEN = re.compile(r"%[^\n]*|\s+|:-|\?-|[a-zA-Z_][a-zA-Z_0-9]*|[(),.!]|.", re.DOTALL)

def lex(source):
    line, column = 1, 1
    for match in TOKEN.finditer(source):
        value = match.group()
        if not value.isspace() and not value.startswith("%"):
            yield value, line, column
        if "\n" in value:
            line += value.count("\n")
            column = len(value.rsplit("\n", 1)[1]) + 1
        else:
            column += len(value)
    yield "", line, column

class Parser:
    def __init__(self, source, label):
        self.tokens = iter(lex(source))
        self.token = next(self.tokens)
        self.label = label
        self.variables = {}
        self.anonymous = 0

    def error(self, message):
        value, line, column = self.token
        raise SyntaxIssue(f"{self.label}:{line}:{column}: {message}；读到 {value or '文件末尾'!r}")

    def advance(self):
        value = self.token[0]
        self.token = next(self.tokens)
        return value

    def accept(self, expected):
        if self.token[0] == expected:
            self.advance()
            return True
        return False

    def expect(self, expected):
        if not self.accept(expected):
            self.error(f"需要 {expected!r}")

    def term(self):
        value = self.token[0]
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
            self.error("需要常量或变量")
        self.advance()
        if value[0].islower():
            return value
        if value == "_":
            self.anonymous += 1
            return Var("_", 0, self.anonymous)
        return self.variables.setdefault(value, Var(value, 0))

    def goal(self, allow_cut=True):
        name, line, column = self.token
        if allow_cut and self.accept("!"):
            return Goal("!", (), line, column)
        if not re.fullmatch(r"[a-z][a-zA-Z0-9_]*", name):
            self.error("需要谓词名")
        self.advance()
        args = []
        if self.accept("("):
            args.append(self.term())
            while self.accept(","):
                args.append(self.term())
            self.expect(")")
        return Goal(name, tuple(args), line, column)

    def conjunction(self):
        goals = [self.goal()]
        while self.accept(","):
            goals.append(self.goal())
        return tuple(goals)

def program(source, label="程序"):
    parser = Parser(source, label)
    clauses = {}
    count = 0
    while parser.token[0]:
        parser.variables.clear()
        head = parser.goal(allow_cut=False)
        body = parser.conjunction() if parser.accept(":-") else ()
        parser.expect(".")
        count += 1
        clauses.setdefault(head.key, []).append(Clause(count, head, body))
    return clauses

def query(source):
    parser = Parser(source, "查询")
    parser.accept("?-")
    goals = parser.conjunction()
    parser.accept(".")
    if parser.token[0]:
        parser.error("查询含多余内容")
    return goals, parser.variables

def display(goal):
    def label(term):
        return term.name if isinstance(term, Var) else term
    return goal.name + ("(" + ",".join(map(label, goal.args)) + ")" if goal.args else "")
