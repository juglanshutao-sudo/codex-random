"""Exact optimal BSTs with successful and unsuccessful search frequencies."""
import argparse
import json
import sys
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from itertools import accumulate
from pathlib import Path


def parse_input(data):
    if not isinstance(data, dict) or set(data) != {"keys", "p", "q"}:
        raise ValueError("JSON 顶层必须包含且只包含 keys、p、q")
    keys, p, q = (data[field] for field in ("keys", "p", "q"))
    if not all(isinstance(x, list) for x in (keys, p, q)):
        raise ValueError("keys、p、q 必须是数组")
    if keys and (type(keys[0]) not in (str, int) or any(type(k) is not type(keys[0]) for k in keys)):
        raise ValueError("键必须全部为字符串或全部为整数")
    if any(a >= b for a, b in zip(keys, keys[1:])):
        raise ValueError("键必须严格递增且互异")
    if len(p) != len(keys) or len(q) != len(keys) + 1:
        raise ValueError("n 个键需要 n 个命中权与 n+1 个间隙权")
    if any(type(w) is not int or w < 0 for weights in (p, q) for w in weights):
        raise ValueError("频数必须为非负整数")
    return keys, p, q


@dataclass
class Table:
    cost: list
    root: list
    candidates: int


def fill(p, q, method):
    """Half-open key intervals [i,j); their q indices include both i and j."""
    if method not in ("full", "knuth"):
        raise ValueError("unknown method")
    n = len(p)
    hits = list(accumulate(p, initial=0))
    gaps = list(accumulate(q, initial=0))
    cost = [[0] * (n + 1) for _ in range(n + 1)]
    root = [[None] * (n + 1) for _ in range(n + 1)]
    candidates = 0
    for width in range(1, n + 1):
        for i in range(n - width + 1):
            j = i + width
            first, last = i, j - 1
            if method == "knuth" and width > 1:
                first, last = root[i][j - 1], root[i + 1][j]
            best = first
            smallest = cost[i][first] + cost[first + 1][j]
            for k in range(first + 1, last + 1):
                subtotal = cost[i][k] + cost[k + 1][j]
                if subtotal < smallest:
                    best, smallest = k, subtotal
            candidates += last - first + 1
            weight = hits[j] - hits[i] + gaps[j + 1] - gaps[i]
            cost[i][j], root[i][j] = weight + smallest, best
    return Table(cost, root, candidates)


def reconstruct(root, keys, p, q):
    """Flat node IDs allow skewed trees to be emitted without recursive JSON."""
    def node_id(i, j):
        return f"gap:{i}" if i == j else f"key:{root[i][j]}"

    n = len(keys)
    nodes = []
    stack = [(0, n, 0)]
    while stack:
        i, j, depth = stack.pop()
        if i == j:
            node = dict(id=node_id(i, j), weight=q[i], comparisons=depth)
        else:
            k = root[i][j]
            node = dict(id=node_id(i, j), key=keys[k], weight=p[k], comparisons=depth + 1,
                        left=node_id(i, k), right=node_id(k + 1, j))
            stack.extend([(k + 1, j, depth + 1), (i, k, depth + 1)])
        nodes.append(node)
    return dict(root=node_id(0, n), nodes=nodes)


def solve(data, method="both"):
    keys, p, q = parse_input(data)
    methods = ("knuth", "full") if method == "both" else (method,)
    tables = {name: fill(p, q, name) for name in methods}
    first = tables[methods[0]]
    for t in tables.values():
        if (t.cost, t.root) != (first.cost, first.root):
            raise ArithmeticError("两种算法的区间表不一致")
    n = len(keys)
    cost = first.cost[0][n]
    weight = sum(p) + sum(q)
    tree = reconstruct(first.root, keys, p, q)
    replay = sum(node["weight"] * node["comparisons"] for node in tree["nodes"])
    if replay != cost:
        raise ArithmeticError("重建树的比较成本与最优成本不一致")
    mean = None
    if weight:
        exact = Fraction(cost, weight)
        mean = format(Decimal(exact.numerator), "f")
        if exact.denominator != 1:
            mean += "/" + format(Decimal(exact.denominator), "f")
    return dict(weight=weight, weighted_comparisons=cost, mean=mean,
                dummy_visit_cost=cost + sum(q), tree_cost=replay,
                candidates={name: t.candidates for name, t in tables.items()},
                tree=tree, roots_by_start=[row[i + 1:] for i, row in enumerate(first.root[:n])])


def main():
    parser = argparse.ArgumentParser(description="按命中与间隙频数重建最优二叉搜索树")
    parser.add_argument("input", help="UTF-8 JSON 文件路径，或 - 从标准输入读取")
    parser.add_argument("--method", choices=("both", "full", "knuth"), default="both")
    args = parser.parse_args()
    previous_limit = getattr(sys, "get_int_max_str_digits", lambda: 0)()
    try:
        source = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        # Each input numeral has at most L digits. At most L terms are
        # multiplied by depths at most L; two length factors cover all outputs.
        length = len(source)
        limit = length + 2 * len(str(length + 1)) + 2
        if previous_limit and previous_limit < limit:
            sys.set_int_max_str_digits(limit)
        result = solve(json.loads(source), args.method)
        encoded = json.dumps(result, ensure_ascii=True, indent=2)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"输入错误：{exc}\n")
    finally:
        if previous_limit:
            sys.set_int_max_str_digits(previous_limit)
    print(encoded)


if __name__ == "__main__":
    main()
