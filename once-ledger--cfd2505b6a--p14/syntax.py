"""共享的源码格式。类型为不可变的二叉树，证明项保留原始行列。"""
from dataclasses import dataclass
import hashlib
import json
import re


class LedgerError(ValueError):
    pass


@dataclass(frozen=True)
class Ty:
    op: str
    left: "Ty | None" = None
    right: "Ty | None" = None

    def __str__(self):
        if self.left is None:
            return self.op
        return f"({self.left} {self.op} {self.right})"


def arrow(a, b):
    return Ty("-o", a, b)


def tensor(a, b):
    return Ty("*", a, b)


ONE = Ty("1")
IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
LEX = re.compile(r"[ \t\r]+|\n|\#[^\n]*|-o|[():;*]|1|[A-Za-z_][A-Za-z_0-9]*|.")
RESERVED = {"unit", "pair", "app", "fun", "split", "bind", "drop1"}


@dataclass(frozen=True)
class Term:
    op: str
    args: tuple = ()
    loc: str = "合成"


def term(op, *args):
    return Term(op, args)


def display(t):
    if t.op == "unit":
        return "unit"
    if t.op == "var":
        return t.args[0]
    return "(" + " ".join([t.op, *(display(x) if isinstance(x, Term) else str(x) for x in t.args)]) + ")"


@dataclass
class Problem:
    linear: dict
    keep: dict
    goal: Ty
    proof: Term | None

    def digest(self):
        statement = {k: {n: str(t) for n, t in v.items()} for k, v in
                     (("linear", self.linear), ("keep", self.keep))}
        statement["goal"] = str(self.goal)
        data = json.dumps(statement, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(data.encode()).hexdigest()


class Parser:
    def __init__(self, source):
        self.tokens = []
        line, column = 1, 1
        for match in LEX.finditer(source):
            word = match[0]
            if not (word.isspace() or word.startswith("#")):
                self.tokens.append((word, f"{line}:{column}"))
            if word == "\n":
                line, column = line + 1, 1
            else:
                column += len(word)
        self.tokens.append(("<EOF>", f"{line}:{column}"))
        self.index = 0

    @property
    def word(self):
        return self.tokens[self.index][0]

    @property
    def loc(self):
        return self.tokens[self.index][1]

    def fail(self, msg):
        raise LedgerError(f"{self.loc}  {msg}（读到 {self.word}）")

    def take(self, expected=None):
        value = self.word
        if value == "<EOF>" or (expected is not None and value != expected):
            self.fail(f"需要 {expected or '更多输入'}")
        self.index += 1
        return value

    def name(self):
        if not IDENT.fullmatch(self.word) or self.word in RESERVED:
            self.fail("需要可绑定的 ASCII 名字")
        return self.take()

    def primary_type(self):
        if self.word == "(":
            self.take()
            out = self.ty()
            self.take(")")
            return out
        if self.word == "1" or IDENT.fullmatch(self.word):
            return Ty(self.take())
        self.fail("需要原子、1 或括号公式")

    def ty(self):
        left = self.primary_type()
        while self.word == "*":
            self.take()
            left = tensor(left, self.primary_type())
        if self.word == "-o":
            self.take()
            return arrow(left, self.ty())
        return left

    def expression(self):
        loc = self.loc
        if self.word == "unit":
            self.take()
            return Term("unit", (), loc)
        if self.word != "(":
            return Term("var", (self.name(),), loc)
        self.take()
        op = self.take()
        if op in ("pair", "app", "drop1"):
            args = (self.expression(), self.expression())
        elif op == "fun":
            args = (self.name(), self.ty(), self.expression())
        elif op == "split":
            args = (self.expression(), self.name(), self.name(), self.expression())
        elif op == "bind":
            args = (self.expression(), self.name(), self.expression())
        else:
            raise LedgerError(f"{loc}  未知构造 {op}")
        self.take(")")
        return Term(op, args, loc)

    def problem(self):
        linear, keep = {}, {}
        goal = proof = None
        while self.word != "<EOF>":
            loc = self.loc
            decl = self.take()
            if decl in ("linear", "keep", "rule"):
                name = self.name()
                if name in linear or name in keep:
                    raise LedgerError(f"{loc}  重复声明 {name}")
                self.take(":")
                ty = self.ty()
                if decl == "rule" and ty.op != "-o":
                    raise LedgerError(f"{loc}  rule 的类型须为线性蕴含")
                (linear if decl == "linear" else keep)[name] = ty
            elif decl == "goal" and goal is None:
                goal = self.ty()
            elif decl == "proof" and proof is None:
                proof = self.expression()
            else:
                raise LedgerError(f"{loc}  未知或重复的声明 {decl}")
            self.take(";")
        if goal is None:
            self.fail("缺少 goal 声明")
        return Problem(linear, keep, goal, proof)


def parse_term(text):
    parser = Parser(text)
    value = parser.expression()
    if parser.word != "<EOF>":
        parser.fail("证明项末尾有多余输入")
    return value
