"""Exact loss-of-block stress tests for small fixed-effect treatment designs."""
import argparse
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
import json


def unique_object(items):
    result = {}
    for name, value in items:
        if name in result:
            raise ValueError(f"duplicate JSON key: {name}")
        result[name] = value
    return result


def load_design(path):
    with open(path, encoding="utf-8") as stream:
        data = json.load(stream, object_pairs_hook=unique_object)
    if not isinstance(data, dict):
        raise ValueError("expected an object with treatments and blocks")
    treatments, blocks = data.get("treatments"), data.get("blocks")
    label = lambda x: isinstance(x, str) and bool(x.strip())
    if not isinstance(treatments, list) or len(treatments) < 2 or not all(map(label, treatments)):
        raise ValueError("treatments must list at least two nonempty string labels")
    if len(set(treatments)) != len(treatments):
        raise ValueError("duplicate treatment label")
    if not isinstance(blocks, dict) or not blocks:
        raise ValueError("blocks must be a nonempty object with named blocks")
    for name, members in blocks.items():
        if not label(name) or not isinstance(members, list) or not members:
            raise ValueError(f"invalid or empty block: {name!r}")
        if any(not label(t) or t not in treatments for t in members):
            raise ValueError(f"unknown treatment in block {name}")
        if len(set(members)) != len(members):
            raise ValueError(f"repeated treatment within block {name}")
    return tuple(treatments), {b: tuple(m) for b, m in blocks.items()}


def exchange(blocks, swap):
    a, x, b, y = swap
    if a == b or a not in blocks or b not in blocks:
        raise ValueError("swap needs two different existing blocks")
    if x not in blocks[a] or y not in blocks[b]:
        raise ValueError("swap treatment missing from indicated block")
    if x == y or y in blocks[a] or x in blocks[b]:
        raise ValueError("exchange must change the slots and keep each block binary")
    result = blocks.copy()
    result[a] = tuple(y if v == x else v for v in blocks[a])
    result[b] = tuple(x if v == y else v for v in blocks[b])
    return result


def inverse(matrix):
    """Gauss-Jordan inversion on a positive definite grounded component."""
    n = len(matrix)
    rows = [row[:] + [F(i == j) for j in range(n)] for i, row in enumerate(matrix)]
    for i, row in enumerate(rows):
        pivot = row[i]
        if not pivot:
            raise ArithmeticError("singular grounded information matrix")
        row[:] = [x / pivot for x in row]
        for j, other in enumerate(rows):
            if j != i and other[i]:
                factor = other[i]
                other[:] = [x - factor * y for x, y in zip(other, row)]
    return [row[n:] for row in rows]


def scenario(treatments, blocks, omitted):
    n = len(treatments)
    positions = {t: i for i, t in enumerate(treatments)}
    info = [[F() for _ in treatments] for _ in treatments]
    adjacency = [set() for _ in treatments]
    for name, members in blocks.items():
        if name == omitted:
            continue
        group = [positions[t] for t in members]
        weight = F(1, len(group))
        for i in group:
            info[i][i] += 1
            adjacency[i].update(group)
            for j in group:
                info[i][j] -= weight

    remaining = set(range(n))
    components = []
    values = {}
    while remaining:
        seed = min(remaining)
        component = {seed}
        queue = [seed]
        while queue:
            neighbors = adjacency[queue.pop()] - component
            component.update(neighbors)
            queue.extend(neighbors)
        remaining -= component
        group = sorted(component)
        components.append([treatments[i] for i in group])
        # Fix the last vertex to zero. All estimable differences are gauge invariant.
        free = group[:-1]
        inv = inverse([[info[i][j] for j in free] for i in free])
        grounded = [row + [F()] for row in inv] + [[F() for _ in group]]
        for i, j in combinations(range(len(group)), 2):
            values[group[i], group[j]] = grounded[i][i] + grounded[j][j] - 2 * grounded[i][j]

    pairs = [
        {"pair": [treatments[i], treatments[j]], "variance_factor": values.get((i, j))}
        for i, j in combinations(range(n), 2)
    ]
    return {"lost": omitted, "components": components, "estimable": len(values),
            "pair_count": len(pairs), "pairs": pairs}


def audit(treatments, blocks, pair):
    cases = [scenario(treatments, blocks, b) for b in [None, *blocks]]
    for case in cases:
        case["selected"] = next(row["variance_factor"] for row in case["pairs"]
                                if set(row["pair"]) == set(pair))
        factors = [r["variance_factor"] for r in case["pairs"]]
        case["worst_all_pairs"] = max(factors) if None not in factors else None
    counts = Counter(t for members in blocks.values() for t in members)
    return {"selected_pair": pair, "replications": {t: counts[t] for t in treatments},
            "blocks": blocks, "cases": cases}


def design_key(blocks):
    return tuple(sorted(tuple(sorted(v)) for v in blocks.values()))


def frontier(treatments, blocks, pair):
    designs = {}
    legal = 0
    for a, b in combinations(blocks, 2):
        for x in blocks[a]:
            for y in blocks[b]:
                if x == y or y in blocks[a] or x in blocks[b]:
                    continue
                swap = [a, x, b, y]
                changed = exchange(blocks, swap)
                legal += 1
                designs.setdefault(design_key(changed), (swap, changed))

    outcomes = []
    for swap, changed in designs.values():
        cases = audit(treatments, changed, pair)["cases"]
        losses = cases[1:]
        minimum = min(c["estimable"] for c in losses)
        robust = minimum == cases[0]["pair_count"]
        outcomes.append({"example_swap": swap, "blocks": changed, "intact_selected": cases[0]["selected"],
                         "min_estimable": minimum, "robust": robust,
                         "worst_after_loss": max(c["worst_all_pairs"] for c in losses) if robust else None})

    groups = Counter((d["intact_selected"], d["worst_after_loss"]) for d in outcomes if d["robust"])
    rows = []
    for (selected, worst), count in sorted(groups.items()):
        dominated = any(a <= selected and b <= worst and (a < selected or b < worst) for a, b in groups)
        rows.append({"intact_selected": selected, "worst_after_loss": worst, "design_count": count,
                     "pareto": not dominated})
    return {"selected_pair": pair, "legal_exchanges": legal, "distinct_designs": len(designs),
            "original_reappears": design_key(blocks) in designs, "robust_designs": sum(groups.values()),
            "robust_groups": rows, "outcomes": outcomes}


def display(result):
    def fmt(value):
        return "不可估" if value is None else str(value)

    print("指定处理差", " − ".join(result["selected_pair"]), "  方差系数以 σ² 为单位")
    if "cases" in result:
        print("失去区组 | 可估对/总数 | 指定对方差系数 | 全体最坏系数")
        for c in result["cases"]:
            print(f"{c['lost'] or '完整'} | {c['estimable']}/{c['pair_count']} | "
                  f"{fmt(c['selected'])} | {fmt(c['worst_all_pairs'])}")
    else:
        print(f"合法交换 {result['legal_exchanges']}，不同设计 {result['distinct_designs']}，"
              f"可承受任意单块损失 {result['robust_designs']}")
        print("完整设计指定对系数 | 任一单块丢失后全体最坏系数 | 设计数 | Pareto")
        for group in result["robust_groups"]:
            print(f"{group['intact_selected']} | {group['worst_after_loss']} | "
                  f"{group['design_count']} | {'是' if group['pareto'] else '否'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("audit", "frontier"))
    parser.add_argument("input", help="UTF-8 JSON block design")
    parser.add_argument("--pair", nargs=2, metavar=("LEFT", "RIGHT"), required=True)
    parser.add_argument("--swap", nargs=4, metavar=("BLOCK1", "FROM1", "BLOCK2", "FROM2"))
    parser.add_argument("--json", action="store_true", help="exact fractions as strings; null denotes inestimability")
    args = parser.parse_args()
    try:
        treatments, blocks = load_design(args.input)
        if args.pair[0] == args.pair[1] or any(t not in treatments for t in args.pair):
            raise ValueError("--pair needs two distinct declared treatments")
        if args.swap:
            blocks = exchange(blocks, args.swap)
        calculate = audit if args.mode == "audit" else frontier
        result = calculate(treatments, blocks, args.pair)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"input error: {exc}\n")
    if args.json:
        print(json.dumps(result, default=str, ensure_ascii=False, indent=2))
    else:
        display(result)


if __name__ == "__main__":
    main()
