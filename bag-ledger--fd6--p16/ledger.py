"""Typed, count-preserving relational algebra over ordered, named schemas."""
import operator
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from heapq import nsmallest
from itertools import chain


class LedgerError(ValueError):
    pass


def fail(path, message):
    raise LedgerError(f"{path}: {message}")


def fields(obj, path, required, optional=()):
    if not isinstance(obj, dict):
        fail(path, "expected an object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing:
        fail(path, "missing field(s) " + ", ".join(sorted(missing)))
    if extra:
        fail(path, "unexpected field(s) " + ", ".join(sorted(extra)))


def array(value, path):
    if not isinstance(value, list):
        fail(path, "expected an array")
    return value


def name(value, path):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        fail(path, "expected an ASCII identifier, e.g. station_id")
    return value


TYPES = {int: "int", str: "text", bool: "bool"}
OPS = {"=": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
       ">": operator.gt, ">=": operator.ge}
SET_OPS = ("union_all", "intersect_all", "except_all")


def check_row(value, schema, path):
    row = array(value, path)
    if len(row) != len(schema):
        fail(path, f"expected {len(schema)} values, got {len(row)}")
    for i, ((column, kind), item) in enumerate(zip(schema, row)):
        if TYPES.get(type(item)) != kind:
            fail(f"{path}[{i}]", f"{column} expects {kind}, got {type(item).__name__}")
    return tuple(row)


def column(schema, key, path):
    for index, (col, kind) in enumerate(schema):
        if col == key:
            return index
    fail(path, f"unknown column {key!r}; available: {', '.join(col for col, _ in schema) or '(none)'}")


def table(spec, path):
    fields(spec, path, ["schema"], ["rows", "groups"])
    if ("rows" in spec) == ("groups" in spec):
        fail(path, "supply exactly one of rows or groups")
    schema = []
    for i, pair in enumerate(array(spec["schema"], path + ".schema")):
        p = f"{path}.schema[{i}]"
        if not isinstance(pair, list) or len(pair) != 2:
            fail(p, "expected [column, type]")
        col = name(pair[0], p)
        if any(existing == col for existing, _ in schema):
            fail(p, f"repeated column {col}")
        if pair[1] not in TYPES.values():
            fail(p, "type must be int, text or bool")
        schema.append((col, pair[1]))
    rows = Counter()
    source = "rows" if "rows" in spec else "groups"
    for i, item in enumerate(array(spec[source], path + "." + source)):
        p = f"{path}.{source}[{i}]"
        count = 1
        if source == "groups":
            fields(item, p, ["row", "count"])
            count = item["count"]
            if type(count) is not int or count <= 0:
                fail(p + ".count", "multiplicity must be a positive integer")
            item = item["row"]
            p += ".row"
        rows[check_row(item, schema, p)] += count
    return tuple(schema), rows


@dataclass
class Plan:
    op: str
    path: str
    schema: tuple
    args: object
    children: tuple = ()
    rows: Counter = field(default_factory=Counter)


def operand(spec, schema, path):
    if not isinstance(spec, dict) or len(spec) != 1:
        fail(path, "expected {col: name} or {lit: value}")
    if "col" in spec:
        idx = column(schema, spec["col"], path)
        return schema[idx][1], lambda row: row[idx]
    if "lit" in spec and type(spec["lit"]) in TYPES:
        return TYPES[type(spec["lit"])], lambda row: spec["lit"]
    fail(path, "expected a column or int/text/bool literal")


def plan(spec, catalog, path="query", depth=0):
    if depth > 64:
        fail(path, "query nesting exceeds 64")
    if not isinstance(spec, dict) or not isinstance(spec.get("op"), str):
        fail(path, "expected an operator object with a string op")
    op = spec["op"]

    def child(key):
        return plan(spec[key], catalog, path + "." + key, depth + 1)

    if op == "scan":
        fields(spec, path, ["op", "table"], ["as"])
        key = name(spec["table"], path + ".table")
        if key not in catalog:
            fail(path + ".table", f"unknown table {key}")
        schema, rows = catalog[key]
        if "as" in spec:
            alias = name(spec["as"], path + ".as")
            schema = tuple((f"{alias}.{c}", t) for c, t in schema)
        return Plan(op, path, schema, key, rows=rows)
    if op in ("project", "filter", "distinct"):
        extra = {"project": ["columns"], "filter": ["where"], "distinct": []}[op]
        fields(spec, path, ["op", "input", *extra])
        left = child("input")
        schema = left.schema
        args = None
        if op == "project":
            positions, output = [], []
            for i, entry in enumerate(array(spec["columns"], path + ".columns")):
                p = f"{path}.columns[{i}]"
                if isinstance(entry, list) and len(entry) == 2:
                    source, target = entry
                    name(target, p)
                elif isinstance(entry, str):
                    source = target = entry
                else:
                    fail(p, "expected source name or [source, output_name]")
                index = column(schema, source, p)
                if any(c == target for c, _ in output):
                    fail(p, f"duplicate output name {target}")
                positions.append(index)
                output.append((target, schema[index][1]))
            args, schema = tuple(positions), tuple(output)
        if op == "filter":
            cond = spec["where"]
            p = path + ".where"
            fields(cond, p, ["left", "cmp", "right"])
            lt, lhs = operand(cond["left"], schema, p + ".left")
            rt, rhs = operand(cond["right"], schema, p + ".right")
            cmp = cond["cmp"]
            if not isinstance(cmp, str) or cmp not in OPS:
                fail(p + ".cmp", f"expected one of {', '.join(OPS)}")
            if lt != rt:
                fail(p, f"comparison requires equal types, got {lt} and {rt}")
            if lt == "bool" and cmp not in ("=", "!="):
                fail(p, "bool supports = and != only")
            args = lambda row: OPS[cmp](lhs(row), rhs(row))
        return Plan(op, path, schema, args, (left,))
    if op in (*SET_OPS, "join"):
        extra = ["on"] if op == "join" else []
        fields(spec, path, ["op", "left", "right", *extra])
        left, right = child("left"), child("right")
        args, schema = None, left.schema
        if op == "join":
            pairs = array(spec["on"], path + ".on")
            if not pairs:
                fail(path + ".on", "supply at least one pair of join columns")
            args = []
            for i, pair in enumerate(pairs):
                p = f"{path}.on[{i}]"
                if not isinstance(pair, list) or len(pair) != 2:
                    fail(p, "expected [left_column, right_column]")
                a = column(left.schema, pair[0], p)
                b = column(right.schema, pair[1], p)
                if left.schema[a][1] != right.schema[b][1]:
                    fail(p, f"join type mismatch: {left.schema[a][1]} and {right.schema[b][1]}")
                args.append((a, b))
            schema = left.schema + right.schema
            cols = [c for c, t in schema]
            if len(set(cols)) != len(cols):
                fail(path, "join column names overlap; use scan as or project aliases")
        elif left.schema != right.schema:
            fail(path, f"ordered schemas must match: left {left.schema}, right {right.schema}")
        return Plan(op, path, schema, args, (left, right))
    fail(path + ".op", f"unknown operator {op!r}")


def pick(row, indices):
    return tuple(row[i] for i in indices)


def evaluate(node):
    if node.op == "scan":
        return
    for child in node.children:
        evaluate(child)
    left = node.children[0].rows
    out = Counter()
    if node.op == "project":
        for row, n in left.items():
            out[pick(row, node.args)] += n
    elif node.op == "filter":
        out = Counter({r: n for r, n in left.items() if node.args(r)})
    elif node.op == "distinct":
        out = Counter({r: 1 for r in left})
    else:
        right = node.children[1].rows
        if node.op == "union_all":
            out = left + right
        elif node.op == "except_all":
            out = left - right
        elif node.op == "intersect_all":
            out = left & right
        elif node.op == "join":
            right_index = defaultdict(list)
            ai, bi = zip(*node.args)
            for row, count in right.items():
                right_index[pick(row, bi)].append((row, count))
            for row, count in left.items():
                for match, n in right_index.get(pick(row, ai), ()):
                    out[row + match] += count * n
    node.rows = out


def workbook(doc):
    fields(doc, "$", ["tables", "queries"])
    if not isinstance(doc["tables"], dict) or not isinstance(doc["queries"], dict):
        fail("$", "tables and queries must be named objects")
    catalog = {name(k, "$.tables"): table(v, "$.tables." + k) for k, v in doc["tables"].items()}
    for k in doc["queries"]:
        name(k, "$.queries")
    return catalog, doc["queries"]


def inspect(node):
    return dict(path=node.path, op=node.op, schema=node.schema, total=sum(node.rows.values()),
                distinct=len(node.rows), children=[inspect(c) for c in node.children])


def explain(node, target, limit=64):
    """Return a bounded tree of tuple-specific counts. Counts themselves are exact."""
    remaining = limit

    def visit(n, row):
        nonlocal remaining
        remaining -= 1
        result = dict(path=n.path, op=n.op, row=row, count=n.rows[row])
        if n.op == "scan":
            result["table"] = n.args
            return result
        left = n.children[0]
        if n.op == "project":
            result["rule"] = "sum of input groups projecting here"
            candidates = ((left, r) for r in sorted(left.rows) if pick(r, n.args) == row)
        elif n.op == "filter":
            result["rule"] = "predicate passes" if n.args(row) else "predicate rejects"
            candidates = [(left, row)]
        elif n.op == "distinct":
            result["rule"] = "one if present"
            candidates = [(left, row)]
        elif n.op == "join":
            a, b = row[:len(left.schema)], row[len(left.schema):]
            equal = all(a[i] == b[j] for i, j in n.args)
            result["rule"] = "multiply matching counts" if equal else "join keys differ"
            candidates = [(left, a), (n.children[1], b)]
        else:
            result["rule"] = {"union_all": "add counts", "intersect_all": "minimum count",
                              "except_all": "subtract and clamp at zero"}[n.op]
            candidates = [(child, row) for child in n.children]
        result["inputs"] = []
        for child, source in candidates:
            if remaining == 0:
                result["truncated"] = True
                break
            result["inputs"].append(visit(child, source))
        return result

    return visit(node, target)


def bag_difference(actual, expected, limit):
    """Summarize all multiplicity differences. Retain a sorted prefix for display."""
    extra = actual.rows - expected.rows
    missing = expected.rows - actual.rows
    different_groups = len(extra) + len(missing)
    rows = nsmallest(limit, chain(extra, missing))
    differences = [
        dict(row=row, actual=actual.rows[row], expected=expected.rows[row],
             delta=actual.rows[row] - expected.rows[row]) for row in rows
    ]
    return dict(actual=actual.path, expected=expected.path, schema=actual.schema,
                equal=different_groups == 0, different_groups=different_groups,
                extra_copies=sum(extra.values()), missing_copies=sum(missing.values()),
                differences=differences, omitted_groups=different_groups - len(rows))
