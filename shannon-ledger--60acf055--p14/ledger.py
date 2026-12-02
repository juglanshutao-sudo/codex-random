"""Compare Boolean formulas with reduced ordered binary decision diagrams (ROBDDs)."""
import argparse
import json
from pathlib import Path
import re
import sys


NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
TOKEN = re.compile(r"\s+|<->|->|[()!&|^01]|[A-Za-z_][A-Za-z_0-9]*")
PRIORITY = {"<->": 1, "->": 2, "|": 3, "^": 4, "&": 5, "!": 6}
BINARY = {
    "&": lambda a, b: a & b, "|": lambda a, b: a | b,
    "^": lambda a, b: a ^ b, "->": lambda a, b: (1 - a) | b,
    "<->": lambda a, b: int(a == b),
}


class ResourceLimit(Exception):
    pass


def program(source, names):
    """Validate and compile to postfix, including right-associative implication."""
    if not isinstance(source, str):
        raise ValueError("formula must be a string")
    output, ops = [], []
    want_operand = True
    pos = 0
    while pos < len(source):
        match = TOKEN.match(source, pos)
        if not match:
            raise ValueError(f"unexpected character at column {pos + 1}: {source[pos]!r}")
        token = match.group()
        column = pos + 1
        pos = match.end()
        if token.isspace():
            continue
        if want_operand:
            if token in ("(", "!"):
                ops.append(token)
                continue
            if token not in ("0", "1") and token not in names:
                if NAME.fullmatch(token):
                    raise ValueError(f"undeclared variable {token!r} at column {column}")
                raise ValueError(f"expected operand at column {column}")
            output.append(token)
            want_operand = False
        elif token == ")":
            while ops and ops[-1] != "(":
                output.append(ops.pop())
            if not ops:
                raise ValueError(f"unmatched ')' at column {column}")
            ops.pop()
        elif token in BINARY:
            while ops and ops[-1] != "(":
                top = PRIORITY[ops[-1]]
                if top < PRIORITY[token] or (top == PRIORITY[token] and token == "->"):
                    break
                output.append(ops.pop())
            ops.append(token)
            want_operand = True
        else:
            raise ValueError(f"expected binary operator at column {column}")
    if want_operand:
        raise ValueError("expected operand at end of formula")
    if "(" in ops:
        raise ValueError("unclosed '('")
    return output + ops[::-1]


def interpret(postfix, atom, negate, combine):
    stack = []
    for token in postfix:
        if token == "!":
            stack[-1] = negate(stack[-1])
        elif token in BINARY:
            right = stack.pop()
            stack[-1] = combine(token, stack[-1], right)
        else:
            stack.append(int(token) if token in ("0", "1") else atom(token))
    return stack[0]


def replay(postfix, assignment):
    return bool(interpret(postfix, assignment.__getitem__, lambda a: 1 - a,
                          lambda op, a, b: BINARY[op](a, b)))


class Manager:
    def __init__(self, order, node_limit, cache_limit):
        self.order = order
        self.ranks = {name: i for i, name in enumerate(order)}
        self.node_limit = node_limit
        self.cache_limit = cache_limit
        self.nodes = [(len(order), 0, 0), (len(order), 1, 1)]
        self.unique = {}
        self.cache = {}

    def make(self, level, low, high):
        if low == high:
            return low
        key = level, low, high
        if key not in self.unique:
            if len(self.unique) >= self.node_limit:
                raise ResourceLimit(f"node budget {self.node_limit} exhausted")
            self.unique[key] = len(self.nodes)
            self.nodes.append(key)
        return self.unique[key]

    def cofactors(self, node, level):
        rank, low, high = self.nodes[node]
        return (low, high) if rank == level else (node, node)

    def apply(self, op, a, b):
        def key(i, j):
            if op != "->" and j < i:
                i, j = j, i
            return op, i, j

        start = key(a, b)
        # A postorder frame holds the two cofactor keys after splitting once.
        pending = [(start, None)]
        while pending:
            current, children = pending.pop()
            if current in self.cache:
                continue
            _, a, b = current
            if children is not None:
                level, low, high = children
                value = self.make(level, self.cache[low], self.cache[high])
            elif a < 2 and b < 2:
                value = BINARY[op](a, b)
            elif a == b:
                value = a if op in ("&", "|") else int(op != "^")
            elif op == "&" and a < 2:
                value = b if a else 0
            elif op == "|" and a < 2:
                value = 1 if a else b
            elif op == "^" and a == 0:
                value = b
            else:
                level = min(self.nodes[a][0], self.nodes[b][0])
                al, ah = self.cofactors(a, level)
                bl, bh = self.cofactors(b, level)
                low, high = key(al, bl), key(ah, bh)
                pending.append((current, (level, low, high)))
                pending.extend(((high, None), (low, None)))
                continue
            if len(self.cache) >= self.cache_limit:
                raise ResourceLimit(f"Apply cache budget {self.cache_limit} exhausted")
            self.cache[current] = value
        return self.cache[start]

    def compile(self, postfix):
        return interpret(postfix, lambda v: self.make(self.ranks[v], 0, 1),
                         lambda n: self.apply("^", n, 1), self.apply)

    def reachable(self, root):
        seen = set()
        todo = [root]
        while todo:
            node = todo.pop()
            if node < 2 or node in seen:
                continue
            seen.add(node)
            _, low, high = self.nodes[node]
            todo.extend((low, high))
        return seen

    def counts(self, reachable):
        suffix = {0: 0, 1: 1}
        for node in sorted(reachable):  # children are interned before their parent
            rank, low, high = self.nodes[node]
            def contribution(child):
                return suffix[child] << (self.nodes[child][0] - rank - 1)
            suffix[node] = contribution(low) + contribution(high)
        return suffix

    def witness(self, difference):
        assignment = dict.fromkeys(self.order, False)
        node = difference
        while node > 1:
            level, low, high = self.nodes[node]
            assignment[self.order[level]] = low == 0
            node = high if low == 0 else low
        return assignment


def compare(order, left_program, right_program, node_limit, cache_limit):
    mgr = Manager(order, node_limit, cache_limit)
    try:
        left = mgr.compile(left_program)
        right = mgr.compile(right_program)
        diff = mgr.apply("^", left, right)
    except ResourceLimit as error:
        return {"status": "resource_limit", "order": order, "reason": str(error),
                "allocated": len(mgr.unique), "cache_entries": len(mgr.cache)}
    ids = {"left": left, "right": right, "difference": diff}
    reach = {side: mgr.reachable(root) for side, root in ids.items()}
    union = set.union(*reach.values())
    counts = mgr.counts(union)
    roots = {name: {"id": root, "models": str(counts[root] << mgr.nodes[root][0]),
                    "decisions": len(reach[name])} for name, root in ids.items()}
    nodes = []
    for node in sorted(union):
        level, low, high = mgr.nodes[node]
        nodes.append({"id": node, "variable": order[level], "level": level, "low": low,
                      "high": high, "suffix_models": str(counts[node])})
    witness = None
    if diff:
        values = mgr.witness(diff)
        witness = {"assignment": values, "left": replay(left_program, values), "right": replay(right_program, values)}
        if witness["left"] == witness["right"]:
            raise RuntimeError("internal error: witness failed direct formula evaluation")
    return {"status": "ok", "order": order, "equivalent": left == right, "roots": roots,
            "counterexample": witness, "nodes": nodes,
            "allocated": len(mgr.unique), "cache_entries": len(mgr.cache)}


def names_list(value):
    if not isinstance(value, list) or any(not isinstance(n, str) or not NAME.fullmatch(n) for n in value):
        raise ValueError("variable lists must contain ASCII identifiers")
    if len(value) != len(set(value)):
        raise ValueError("duplicate variable in list")
    return value


def prepare(case, override):
    if not isinstance(case, dict) or set(case) - {"variables", "orders", "left", "right"}:
        raise ValueError("expected an object with variables, left, right, and optional orders")
    if not {"variables", "left", "right"} <= case.keys():
        raise ValueError("required fields: variables, left, right")
    names = names_list(case["variables"])
    if len(names) > 4096:
        raise ValueError("maximum supported universe is 4096 variables")
    universe = set(names)
    original = case.get("orders", [names])
    def validate_orders(orders):
        if not isinstance(orders, list) or not 1 <= len(orders) <= 256:
            raise ValueError("orders must contain 1 to 256 permutations")
        for order in orders:
            if set(names_list(order)) != universe:
                raise ValueError("order must be a permutation of variables")
    validate_orders(original)
    orders = original
    if override:
        orders = [[item.strip() for item in entry.split(",")] if entry else [] for entry in override]
        validate_orders(orders)
    expressions = {}
    for side in ("left", "right"):
        try:
            expressions[side] = program(case[side], universe)
        except ValueError as error:
            raise ValueError(f"{side}: {error}") from error
    return names, orders, expressions


def analyze(case, override, node_limit, cache_limit):
    names, orders, expressions = prepare(case, override)
    return {"schema": "shannon-ledger/1", "variables": names, "left": case["left"],
            "right": case["right"], "universe_models": str(1 << len(names)),
            "node_limit": node_limit, "cache_limit": cache_limit,
            "runs": [compare(order, expressions["left"], expressions["right"], node_limit, cache_limit)
                     for order in orders]}


def show(report, details):
    print(f"L = {report['left']}\nR = {report['right']}\nUniverse: {report['universe_models']} assignments")
    for row in report["runs"]:
        print(f"\nOrder: {' < '.join(row['order']) or '(empty)'}")
        if row["status"] != "ok":
            print("Undetermined:", row["reason"])
            continue
        print("Equivalent" if row["equivalent"] else "Different")
        print("function     root   decisions   models")
        for side, r in row["roots"].items():
            print(f"{side:<12} {r['id']:>4} {r['decisions']:>11}   {r['models']}")
        print(f"Distinct allocated decisions: {row['allocated']}; Apply cache entries: {row['cache_entries']}")
        if row["counterexample"] is not None:
            w = row["counterexample"]
            assignment = " ".join(f"{k}={int(v)}" for k, v in w["assignment"].items()) or "(empty)"
            print(f"Witness: {assignment}  =>  L={int(w['left'])}, R={int(w['right'])}")
        if details:
            print(" id   level   variable          low  high   suffix models    [0=false, 1=true]")
            for n in row["nodes"]:
                print(f"{n['id']:>3} {n['level']:>7}   {n['variable']:<15} {n['low']:>3} {n['high']:>5}   {n['suffix_models']}")


def unique_fields(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON key {k!r}")
        obj[k] = v
    return obj


def natural(text):
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return value


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", help="JSON case file or - for stdin")
    cli.add_argument("--order", action="append", help="override file orders, e.g. --order a,b --order b,a")
    cli.add_argument("--max-nodes", type=natural, default=100000, help="per-order cumulative decision node budget")
    cli.add_argument("--max-cache", type=natural, default=500000, help="per-order Apply-cache entry budget")
    cli.add_argument("--format", choices=["json", "text"], default="text")
    cli.add_argument("--nodes", action="store_true", help="include reachable node table in text (always in JSON)")
    args = cli.parse_args()
    try:
        limit = 2 ** 20
        if args.case == "-":
            raw = sys.stdin.buffer.read(limit + 1)
        else:
            with Path(args.case).open("rb") as source:
                raw = source.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("case file exceeds 1 MiB")
        case = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
        report = analyze(case, args.order, args.max_nodes, args.max_cache)
    except (OSError, ValueError, RecursionError) as error:
        cli.exit(2, f"input error: {error}\n")
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        show(report, args.nodes)
    return 3 if any(row["status"] != "ok" for row in report["runs"]) else 0


if __name__ == "__main__":
    sys.exit(main())
