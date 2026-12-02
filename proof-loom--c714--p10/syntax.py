"""Grammar, immutable formula trees and canonical display shared by both programs."""
import re

TOKEN = re.compile(r'\s+|->|[()!~&|¬∧∨→]|[A-Za-z][A-Za-z_0-9]*')
ALIASES = {"~": "!", "¬": "!", "∧": "&", "∨": "|", "→": "->"}
POWER = {"->": 1, "|": 2, "&": 3}
MAX_TOKENS = 120


def parse(text):
    if not isinstance(text, str) or len(text) > 4096:
        raise ValueError("formula must be text of at most 4096 characters")
    tokens = []
    pos = 0
    while pos < len(text):
        match = TOKEN.match(text, pos)
        if not match:
            raise ValueError(f"unexpected symbol at column {pos + 1}")
        word = match.group()
        if not word.isspace():
            tokens.append((ALIASES.get(word, word), pos + 1))
        pos = match.end()
    if len(tokens) > MAX_TOKENS:
        raise ValueError(f"formula exceeds {MAX_TOKENS} tokens")
    tokens.append(("", len(text) + 1))
    cursor = 0

    def expression(minimum):
        nonlocal cursor
        token, column = tokens[cursor]
        if not token:
            raise ValueError(f"expected formula at column {column}")
        cursor += 1
        if token == "(":
            node = expression(1)
            if tokens[cursor][0] != ")":
                raise ValueError(f"missing ')' at column {tokens[cursor][1]}")
            cursor += 1
        elif token == "!":
            node = ("!", expression(4))
        elif token[0].isalpha():
            node = (token,)
        else:
            raise ValueError(f"expected an atom, negation or '(' at column {column}")
        while POWER.get(tokens[cursor][0], 0) >= minimum:
            op = tokens[cursor][0]
            cursor += 1
            rhs = expression(POWER[op] + (op != "->"))
            node = (op, node, rhs)
        return node

    result = expression(1)
    if tokens[cursor][0]:
        raise ValueError(f"unexpected token at column {tokens[cursor][1]}")
    return result


def show(node):
    if len(node) == 1:
        return node[0]
    if len(node) == 2:
        return "!" + show(node[1])
    return f"({show(node[1])} {node[0]} {show(node[2])})"


def atoms(node):
    if len(node) == 1:
        return {node[0]}
    return set().union(*(atoms(child) for child in node[1:]))
