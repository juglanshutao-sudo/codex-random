"""Recursive descent over a deliberately small, typed predicate grammar."""
from dataclasses import dataclass
import re

from logic import COMPARISONS

MIN_INT, MAX_INT = -(2**63), 2**63 - 1
NAME = re.compile(r"[a-zA-Z_][a-zA-Z_0-9]*", re.ASCII)
TOKEN = re.compile(r"\s+|'(?:[^']|'')*'|-?[0-9]+|[A-Za-z_][A-Za-z_0-9]*|<=|>=|<>|!=|[=<>(),]")
KEYWORDS = set("AND OR NOT IS NULL TRUE FALSE IN BETWEEN DISTINCT FROM".split())


class InputError(ValueError):
    pass


def value_type(value):
    if value is None:
        return None
    if type(value) is int and MIN_INT <= value <= MAX_INT:
        return "integer"
    if type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise InputError("文本须为有效 Unicode 标量序列") from exc
        return "text"
    raise InputError("标量仅接受 NULL、64 位有符号整数或 UTF-8 文本")


@dataclass(frozen=True)
class Node:
    op: str
    start: int
    end: int
    args: tuple = ()
    value: object = None
    kind: str | None = None


class Parser:
    def __init__(self, expression, kinds):
        if not isinstance(expression, str) or len(expression) > 4096:
            raise InputError("谓词须为最多 4096 字符的字符串")
        self.source = expression
        self.kinds = kinds
        self.tokens = []
        self.index = 0
        pos = 0
        while pos < len(expression):
            match = TOKEN.match(expression, pos)
            if not match:
                raise InputError(f"第 {pos + 1} 字符附近出现不支持的记号")
            raw = match.group()
            end = match.end()
            if (raw[-1].isdigit() and re.fullmatch(r"-?[0-9]+", raw)
                    and end < len(expression) and re.match(r"[A-Za-z_]", expression[end])):
                raise InputError(f"第 {end + 1} 字符附近：整数与标识符之间需要分隔")
            if not raw.isspace():
                self.tokens.append((raw, pos, match.end()))
            pos = match.end()
        if len(self.tokens) > 180:
            raise InputError("谓词最多 180 个记号")
        self.tokens.append(("", pos, pos))

    def peek(self):
        return self.tokens[self.index][0].upper()

    def take(self, token):
        if self.peek() != token:
            return False
        self.index += 1
        return True

    def fail(self, msg):
        raise InputError(f"第 {self.tokens[self.index][1] + 1} 字符附近：{msg}")

    def require(self, token):
        if not self.take(token):
            self.fail(f"需要 {token}")

    def node(self, op, start, *args):
        return Node(op, start, self.tokens[self.index - 1][2], args)

    def parse(self):
        result = self.parse_or()
        if self.peek():
            self.fail("谓词后有多余记号")
        return result

    def parse_or(self):
        result = self.parse_and()
        while self.take("OR"):
            result = self.node("OR", result.start, result, self.parse_and())
        return result

    def parse_and(self):
        result = self.parse_not()
        while self.take("AND"):
            result = self.node("AND", result.start, result, self.parse_not())
        return result

    def parse_not(self):
        start = self.tokens[self.index][1]
        if self.take("NOT"):
            return self.node("NOT", start, self.parse_not())
        if self.take("("):
            result = self.parse_or()
            self.require(")")
            result = self.node("GROUP", start, result)
            if self.take("IS"):
                neg = self.take("NOT")
                for target in ("TRUE", "FALSE", "NULL"):
                    if self.take(target):
                        test = ("NOT " if neg else "") + target
                        return Node("TEST", start, self.tokens[self.index - 1][2],
                                    args=(result,), value=test)
                self.fail("括号谓词的 IS 测试须使用 TRUE、FALSE 或 NULL")
            return result
        if (self.peek() == "NULL"
                and self.tokens[self.index + 1][0].upper() in ("", "AND", "OR", ")")):
            self.index += 1
            return self.node("UNKNOWN", start)
        for keyword in ("TRUE", "FALSE"):
            if self.take(keyword):
                return self.node(keyword, start)
        return self.relation()

    def scalar(self):
        raw, start, end = self.tokens[self.index]
        if self.take("NULL"):
            return Node("LITERAL", start, end)
        if raw.startswith("'"):
            value = raw[1:-1].replace("''", "'")
        elif re.fullmatch(r"-?[0-9]+", raw):
            value = int(raw)
        elif NAME.fullmatch(raw) and raw.upper() not in KEYWORDS:
            name = raw.lower()
            if name not in self.kinds:
                self.fail(f"列 {raw} 未声明")
            self.index += 1
            return Node("COLUMN", start, end, value=name, kind=self.kinds[name])
        else:
            self.fail("需要列名、整数、单引号文本或 NULL")
        self.index += 1
        return Node("LITERAL", start, end, value=value, kind=value_type(value))

    def typed_relation(self, op, start, *args):
        if len({arg.kind for arg in args if arg.kind is not None}) > 1:
            self.fail("比较项须同为整数或同为文本，NULL 可与任一类型比较")
        return self.node(op, start, *args)

    def relation(self):
        a = self.scalar()
        if self.take("IS"):
            neg = self.take("NOT")
            if self.take("DISTINCT"):
                self.require("FROM")
                op = "IS NOT DISTINCT FROM" if neg else "IS DISTINCT FROM"
                return self.typed_relation(op, a.start, a, self.scalar())
            self.require("NULL")
            return self.node("IS NOT NULL" if neg else "IS NULL", a.start, a)
        op = self.peek()
        if op in COMPARISONS:
            self.index += 1
            return self.typed_relation(op, a.start, a, self.scalar())
        neg = self.take("NOT")
        if self.take("IN"):
            self.require("(")
            values = [self.scalar()]
            while self.take(","):
                values.append(self.scalar())
            self.require(")")
            return self.typed_relation("NOT IN" if neg else "IN", a.start, a, *values)
        if self.take("BETWEEN"):
            lo = self.scalar()
            self.require("AND")
            return self.typed_relation("NOT BETWEEN" if neg else "BETWEEN",
                                       a.start, a, lo, self.scalar())
        self.fail("需要 IN 或 BETWEEN" if neg else "需要比较、IS、IN 或 BETWEEN 运算符")
