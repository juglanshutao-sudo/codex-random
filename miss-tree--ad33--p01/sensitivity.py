"""Exact one-gap cost envelopes from small-tree enumeration, cross-checked by DP."""
import argparse
import json
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from obst import fill, reconstruct
from research import check_paths
from v0 import path, shapes


def describe(tree, gap):
    if tree is None:
        return (), []
    k, left, right = tree
    left_order, left_path = describe(left, gap)
    right_order, right_path = describe(right, gap)
    return ((k,) + left_order + right_order, [k] + (left_path if gap <= k else right_path))


def enumerate_lines(p, q, gap):
    # Paths of ordered shapes use alternating positions: gap 0, key 0, gap 1, ...
    weights = [w for pair in zip(q, p) for w in pair] + [q[-1]]
    lines = {}
    shape_count = 0
    for tree in shapes(0, len(p)):
        shape_count += 1
        depths = [path(tree, t) for t in range(len(weights))]
        slope = depths[2 * gap]
        intercept = sum(w * d for w, d in zip(weights, depths))
        order, route = describe(tree, gap)
        if slope not in lines or intercept < lines[slope]["base"]:
            lines[slope] = dict(depth=slope, base=intercept, count=0, preorder=order, path=route)
        entry = lines[slope]
        if intercept == entry["base"]:
            entry["count"] += 1
            if order < entry["preorder"]:
                entry.update(preorder=order, path=route)
    return list(lines.values()), shape_count


def optima(lines, t):
    cost = min(line["base"] + line["depth"] * t for line in lines)
    best = [line for line in lines if line["base"] + line["depth"] * t == cost]
    return cost, sorted(best, key=lambda item: item["preorder"])


def envelope(p, q, gap, through):
    lines, shape_count = enumerate_lines(p, q, gap)
    cuts = {Fraction(0)}
    for a, b in combinations(lines, 2):
        t = Fraction(b["base"] - a["base"], a["depth"] - b["depth"])
        if t > 0 and len(optima(lines, t)[1]) > 1:
            cuts.add(t)
    cuts = sorted(cuts)
    samples = {Fraction(t) for t in range(through + 1)} | set(cuts)
    segments = []
    for i, left in enumerate(cuts):
        right = cuts[i + 1] if i + 1 < len(cuts) else None
        t = (left + right) / 2 if right is not None else left + 1
        samples.add(t)
        active = optima(lines, t)[1][0]
        segments.append(dict(after=str(left), before=str(right) if right is not None else None,
                             base=active["base"], depth=active["depth"], path=active["path"],
                             preorder=active["preorder"]))
    rows = []
    for t in sorted(samples):
        cost, best = optima(lines, t)
        denom = t.denominator
        hp, gq = [w * denom for w in p], [w * denom for w in q]
        gq[gap] += t.numerator
        n = len(p)
        full, fast = (fill(hp, gq, method) for method in ("full", "knuth"))
        assert full.root == fast.root and full.cost == fast.cost
        tree = reconstruct(fast.root, list(range(n)), hp, gq)
        replay = Fraction(check_paths(tree, n, hp, gq), denom)
        assert cost == replay == Fraction(full.cost[0][n], denom)
        preorder = tuple(node["key"] for node in tree["nodes"] if "key" in node)
        assert preorder == best[0]["preorder"]
        nodes = {node["id"]: node for node in tree["nodes"]}
        cursor, route = tree["root"], []
        while "key" in nodes[cursor]:
            node = nodes[cursor]
            route.append(node["key"])
            cursor = node["left" if gap <= node["key"] else "right"]
        assert cursor == f"gap:{gap}" and route == best[0]["path"]
        rows.append(dict(t=str(t), boundary=t in cuts, cost=str(cost), replay=str(replay),
                         root=preorder[0] if preorder else None, path=route, depth=len(route),
                         optimal_depths=sorted(row["depth"] for row in best),
                         optimal_shapes=sum(row["count"] for row in best), preorder=preorder))
    return dict(p=p, q=q, gap=gap, integer_scan_through=through, shapes=shape_count,
                best_by_depth=sorted(lines, key=lambda l: l["depth"]),
                segments=segments, samples=rows)


def hit_only_costs(n):
    p, q = [1] * n, [10**8] + [0] * n
    both = fill(p, q, "knuth")
    hits = fill(p, [0] * (n + 1), "knuth")
    record = dict(n=n, p_each=1, q0=q[0])
    for label, table in (("hit_only", hits), ("combined", both)):
        tree = reconstruct(table.root, list(range(n)), p, q)
        cost = check_paths(tree, n, p, q)
        record[label] = dict(root=table.root[0][n], cost=cost,
                             left_gap_depth=next(node["comparisons"] for node in tree["nodes"]
                                                 if node["id"] == "gap:0"))
    record["extra_comparisons"] = record["hit_only"]["cost"] - record["combined"]["cost"]
    return record


def main():
    parser = argparse.ArgumentParser(description="穷举小树求间隙权成本下包络，并核对独立逐路径总数")
    parser.add_argument("output", type=Path, help="保存完整 JSON 的路径")
    args = parser.parse_args()
    runs = {
        "internal": envelope([1, 6, 8, 0, 3, 5, 3], [3, 8, 7, 2, 6, 3, 7, 4], 3, 40),
        "edge": envelope([1, 1, 1], [0, 0, 0, 0], 0, 10),
        "zero": envelope([0, 0, 0, 0], [0] * 5, 2, 4),
        "hit_only_costs": [hit_only_costs(n) for n in (3, 7, 15, 31, 63, 127)],
    }
    args.output.write_text(json.dumps(runs, indent=2) + "\n", encoding="utf-8")
    for label in ("internal", "edge", "zero"):
        record = runs[label]
        print(label, "shapes", record["shapes"], "verified points", len(record["samples"]),
              "segments", [(s["after"], s["before"], s["base"], s["depth"]) for s in record["segments"]])


if __name__ == "__main__":
    main()
