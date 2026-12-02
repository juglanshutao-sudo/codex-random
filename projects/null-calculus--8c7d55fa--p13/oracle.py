"""Generate fixed-shape normal SELECTs from known operators and bound scalars."""
import sqlite3
from logic import truth


def render(node, identifiers, params):
    op = node.op
    if op == "COLUMN":
        return identifiers[node.value]
    if op == "LITERAL":
        params.append(node.value)
        return f"?{len(params)}"
    if op == "UNKNOWN":
        return "NULL"
    children = [render(child, identifiers, params) for child in node.args]
    if op in ("TRUE", "FALSE"):
        return op
    a = children[0]
    if op == "GROUP":
        return f"({a})"
    if op == "NOT":
        return f"(NOT {a})"
    if op in ("IS NULL", "IS NOT NULL"):
        return f"({a} {op})"
    if op == "TEST":
        return f"({a} IS {node.value})"
    b = children[1]
    if op in ("BETWEEN", "NOT BETWEEN"):
        return f"({a} {op} {b} AND {children[2]})"
    if op in ("IN", "NOT IN"):
        return f"({a} {op} ({', '.join(children[1:])}))"
    return f"({a} {op} {b})"


class Oracle:
    def __init__(self, names, roots):
        self.db = sqlite3.connect(":memory:")
        self.names = names
        identifiers = {name: f"c{i}" for i, name in enumerate(names)}
        params = [None] * len(names)
        expressions = [render(root, identifiers, params) for root in roots]
        aliases = ", ".join(identifiers.values()) or "dummy"
        holders = ", ".join(f"?{i+1}" for i in range(len(names))) or "1"
        tests = [f"EXISTS (SELECT 1 FROM t WHERE {expr})" for expr in expressions]
        self.query = (f"WITH t({aliases}) AS (VALUES ({holders})) "
                      f"SELECT {', '.join(expressions + tests)} FROM t")
        self.literals = params[len(names):]

    def check(self, row, values):
        result = self.db.execute(self.query, [row[n] for n in self.names] + self.literals).fetchone()
        width = len(values)
        if ([truth(value) for value in result[:width]] != values or
                list(result[width:]) != [v.value == "TRUE" for v in values]):
            raise RuntimeError(f"SQLite 对照失败，行值 {row!r}")

    def close(self):
        self.db.close()
