"""Iterative parsing. Child IDs always precede parent IDs in the returned list."""
from dataclasses import dataclass
import re


class Problem(ValueError):
    """An actionable input, bytecode or certificate error."""


NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
NAT = re.compile(r"[0-9]{1,64}")
TOKEN = re.compile(r"\s+|[0-9]+|[A-Za-z_][A-Za-z_0-9]*|[()+*/-]")
MAX_SOURCE = 8192
MAX_NODES = 1023
BINARY = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV"}
PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "neg": 3, "pos": 3}


@dataclass(frozen=True)
class Node:
    op: str
    value: str
    children: tuple[int, ...]
    offset: int


def parse(source):
    if type(source) is not str or len(source) > MAX_SOURCE:
        raise Problem(f"source must be text of at most {MAX_SOURCE} characters")
    nodes, operands, operators = [], [], []

    def add(op, value, children, offset):
        if len(nodes) == MAX_NODES:
            raise Problem(f"expression exceeds {MAX_NODES} nodes")
        operands.append(len(nodes))
        nodes.append(Node(op, value, children, offset))

    def reduce_top():
        symbol, offset = operators.pop()
        last = operands.pop()
        if symbol in ("neg", "pos"):
            add(symbol.upper(), "", (last,), offset)
        else:
            add(BINARY[symbol], "", (operands.pop(), last), offset)

    offset, need_operand = 0, True
    while offset < len(source):
        match = TOKEN.match(source, offset)
        if not match:
            raise Problem(f"offset {offset}: illegal character {source[offset]!r}")
        token, start, offset = match.group(), offset, match.end()
        if token.isspace():
            continue
        if need_operand:
            if token in ("+", "-", "("):
                operators.append(({"+": "pos", "-": "neg"}.get(token, token), start))
                continue
            if NAME.fullmatch(token):
                add("LOAD", token, (), start)
            elif NAT.fullmatch(token):
                add("PUSH", str(int(token)), (), start)
            else:
                raise Problem(f"offset {start}: expected name, literal (1–64 digits) or '('")
            need_operand = False
        elif token in BINARY:
            while (operators and operators[-1][0] != "("
                   and PRECEDENCE[operators[-1][0]] >= PRECEDENCE[token]):
                reduce_top()
            operators.append((token, start))
            need_operand = True
        elif token == ")":
            while operators and operators[-1][0] != "(":
                reduce_top()
            if not operators:
                raise Problem(f"offset {start}: unmatched ')'")
            operators.pop()
        else:
            raise Problem(f"offset {start}: expected operator or ')'")
    if need_operand:
        raise Problem(f"offset {offset}: expected operand")
    while operators:
        if operators[-1][0] == "(":
            raise Problem(f"offset {operators[-1][1]}: unmatched '('")
        reduce_top()
    return nodes
