"""Infix to postfix, with no Python evaluation and no recursive parsing."""
import re

NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
TOKEN = re.compile(r"\s+|<->|->|[!~&^|()01]|[A-Za-z_][A-Za-z_0-9]*")
PRECEDENCE = {"<->": 1, "->": 2, "|": 3, "^": 4, "&": 5, "!": 6, "~": 6}
RIGHT_ASSOCIATIVE = {"->", "!", "~"}


def parse(source):
    if not isinstance(source, str) or len(source) > 65536:
        raise ValueError("formula must be text of at most 65536 characters")
    output, operators, names = [], [], set()
    expect_operand = True
    cursor = 0
    while cursor < len(source):
        match = TOKEN.match(source, cursor)
        column = cursor + 1
        if match is None:
            raise ValueError(f"unknown character at column {column}")
        token = match.group()
        cursor = match.end()
        if token.isspace():
            continue
        if expect_operand:
            if token in ("!", "~", "("):
                operators.append((token, column))
            elif NAME.fullmatch(token) or token in ("0", "1"):
                if NAME.fullmatch(token):
                    names.add(token)
                output.append(token)
                expect_operand = False
            else:
                raise ValueError(f"expected a variable, constant or unary operator at column {column}")
        elif token == ")":
            while operators and operators[-1][0] != "(":
                output.append(operators.pop()[0])
            if not operators:
                raise ValueError(f"unmatched ')' at column {column}")
            operators.pop()
        elif token in PRECEDENCE and token not in ("!", "~"):
            while operators and operators[-1][0] != "(":
                prev = PRECEDENCE[operators[-1][0]]
                if prev < PRECEDENCE[token] or (prev == PRECEDENCE[token] and token in RIGHT_ASSOCIATIVE):
                    break
                output.append(operators.pop()[0])
            operators.append((token, column))
            expect_operand = True
        else:
            raise ValueError(f"expected a binary operator at column {column}")
    if expect_operand:
        raise ValueError(f"expected an operand at column {len(source) + 1}")
    for token, column in reversed(operators):
        if token == "(":
            raise ValueError(f"unclosed '(' at column {column}")
        output.append(token)
    return output, names


def compile_program(manager, program):
    stack = []
    for token in program:
        if token in ("!", "~"):
            stack[-1] = manager.apply("^", stack[-1], 1)
        elif token in PRECEDENCE:
            right = stack.pop()
            stack[-1] = manager.apply(token, stack[-1], right)
        elif token in ("0", "1"):
            stack.append(int(token))
        else:
            stack.append(manager.node(manager.levels[token], 0, 1))
    return stack[0]
