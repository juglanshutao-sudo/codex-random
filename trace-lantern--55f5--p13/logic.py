"""Finite-trace parser and bottom-up evaluation."""
import re
from dataclasses import dataclass


def until_columns(guard, goal):
    truth = bytearray(len(goal))
    focus = [0] * len(goal)
    for i in reversed(range(len(goal))):
        if goal[i] or not guard[i] or i + 1 == len(goal):
            truth[i] = goal[i]
            focus[i] = i
        else:
            truth[i] = truth[i + 1]
            focus[i] = focus[i + 1]
    return truth, focus


ATOM = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
LEXEME = re.compile(r"\s+|->|[!&|()]|[A-Za-z_][A-Za-z_0-9]*")
UNARY = {"!", "X", "F", "G"}
BINDING = {"->": 1, "|": 2, "&": 3, "U": 4, **dict.fromkeys(UNARY, 5)}
RESERVED = set(BINDING) | {"true", "false"}


@dataclass(frozen=True)
class Node:
    op: str
    args: tuple
    text: str


def parse(source):
    """Iterative operator-precedence parser. Indices are stable postorder IDs."""
    nodes, ids, operands, operators = [], {}, [], []
    need_operand = True

    def push(op, args, spelling):
        key = (op, args, spelling)
        if key not in ids:
            ids[key] = len(nodes)
            nodes.append(Node(op, args, spelling))
        operands.append(ids[key])

    def reduce_one():
        op, _ = operators.pop()
        right = operands.pop()
        if op in UNARY:
            push(op, (right,), f"{op} {nodes[right].text}")
        else:
            left = operands.pop()
            push(op, (left, right), f"({nodes[left].text} {op} {nodes[right].text})")

    pos = count = 0
    while pos < len(source):
        match = LEXEME.match(source, pos)
        if not match:
            raise ValueError(f"unexpected character at column {pos + 1}")
        token, column = match.group(), pos + 1
        pos = match.end()
        if token.isspace():
            continue
        count += 1
        if count > 512:
            raise ValueError("formula exceeds 512 tokens")
        if need_operand:
            if token == "(" or token in UNARY:
                operators.append((token, column))
            elif ATOM.fullmatch(token) and token not in BINDING:
                push("const" if token in ("true", "false") else "atom", (), token)
                need_operand = False
            else:
                raise ValueError(f"expected operand at column {column}")
        elif token == ")":
            while operators and operators[-1][0] != "(":
                reduce_one()
            if not operators:
                raise ValueError(f"unexpected ')' at column {column}")
            operators.pop()
        elif token in BINDING and token not in UNARY:
            while operators and operators[-1][0] != "(":
                top = operators[-1][0]
                if BINDING[top] < BINDING[token] or (top == token and token in {"U", "->"}):
                    break
                reduce_one()
            operators.append((token, column))
            need_operand = True
        else:
            raise ValueError(f"expected operator at column {column}")
    if need_operand:
        raise ValueError(f"expected operand at column {len(source) + 1}")
    while operators:
        if operators[-1][0] == "(":
            raise ValueError(f"unclosed '(' at column {operators[-1][1]}")
        reduce_one()
    return nodes, operands[0]


class Evaluation:
    def __init__(self, nodes, events):
        self.nodes = nodes
        self.size = len(events)
        self.values = []
        self.focus = {}
        for number, node in enumerate(nodes):
            op = node.op
            if op == "atom":
                values = bytearray(node.text in event for event in events)
            elif op == "const":
                values = bytearray([node.text == "true"]) * self.size
            else:
                left = self.values[node.args[0]]
                if op == "!":
                    values = bytearray(not bit for bit in left)
                elif op == "X":
                    values = left[1:] + bytes([0])
                elif op in ("G", "F"):
                    target = op == "F"
                    values = bytearray(self.size)
                    positions = [0] * self.size
                    found = self.size
                    for index in reversed(range(self.size)):
                        if left[index] == target:
                            found = index
                        values[index] = target if found < self.size else not target
                        positions[index] = min(found, self.size - 1)
                    self.focus[number] = positions
                else:
                    right = self.values[node.args[1]]
                    if op == "U":
                        values, self.focus[number] = until_columns(left, right)
                    elif op == "&":
                        values = bytearray(a and b for a, b in zip(left, right))
                    elif op == "|":
                        values = bytearray(a or b for a, b in zip(left, right))
                    elif op == "->":
                        values = bytearray(not a or b for a, b in zip(left, right))
            self.values.append(values)

    def explain(self, number, at):
        node = self.nodes[number]
        op, args = node.op, node.args
        value = bool(self.values[number][at])
        focus = at
        required = []

        def require(child, lo=at, hi=at):
            if lo <= hi:
                required.append({"node": child, "from": lo, "to": hi,
                                 "value": bool(self.values[child][lo])})

        if op == "atom":
            rule = "atom-present" if value else "atom-absent"
        elif op == "const":
            rule = "literal"
        elif op == "!":
            rule = "negation"
            require(args[0])
        elif op == "X":
            if at + 1 == self.size:
                rule = "no-successor"
            else:
                focus = at + 1
                rule = "next-event"
                require(args[0], focus, focus)
        elif op in ("F", "G"):
            focus = self.focus[number][at]
            if (op == "F") == value:
                rule = "first-witness" if value else "first-violation"
                require(args[0], at, focus - 1)
                require(args[0], focus, focus)
            else:
                rule = "suffix-all-true" if value else "suffix-all-false"
                require(args[0], at, focus)
        elif op == "U":
            focus = self.focus[number][at]
            guard, goal = args
            if value:
                rule = "until-witness"
                require(guard, at, focus - 1)
                require(goal, at, focus - 1)
                require(goal, focus, focus)
            else:
                require(goal, at, focus)
                require(guard, at, focus - 1)
                if not self.values[guard][focus]:
                    rule = "until-guard-broken"
                    require(guard, focus, focus)
                else:
                    rule = "until-goal-missing"
        else:
            left, right = args
            lv, rv = self.values[left][at], self.values[right][at]
            rule = {"&": "conjunction", "|": "disjunction", "->": "implication"}[op]
            if op == "->" and value:
                require(left if not lv else right)
            elif op == "&" and not value:
                require(left if not lv else right)
            elif op == "|" and value:
                require(left if lv else right)
            else:
                require(left)
                require(right)
        return {"node": number, "at": at, "value": value, "rule": rule,
                "focus": focus, "children": required}

    def proof(self, number, at):
        """Merge child intervals once all their parents have contributed."""
        needed = {number: [(at, at)]}
        for current in range(number, -1, -1):
            last = -1
            for lo, hi in sorted(needed.pop(current, ())):
                for position in range(max(lo, last + 1), hi + 1):
                    step = self.explain(current, position)
                    yield step
                    for edge in step["children"]:
                        needed.setdefault(edge["node"], []).append((edge["from"], edge["to"]))
                last = max(last, hi)
