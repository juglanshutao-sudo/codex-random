#!/usr/bin/env python3
"""Choose a portfolio for one supplied, budgeted river tree."""
import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import sys

from passage import Barrier, River, budget_curve, exhaustive, greedy, optimize, path_scorer


def no_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"重复的 JSON 键 {key!r}")
        obj[key] = value
    return obj


def fields(obj, expected, label):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise ValueError(f"{label} 必须包含且仅包含字段 {', '.join(expected)}")


def whole(value, low, label):
    if type(value) is not int or value < low:
        raise ValueError(f"{label} 必须是至少为 {low} 的整数")
    return value


def identifier(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} 必须是非空字符串")
    return value


def read_river(path):
    with path.open(encoding="utf-8") as f:
        data = json.load(f, parse_float=Decimal, parse_constant=Decimal, object_pairs_hook=no_duplicates)
    fields(data, ("reaches", "barriers", "budget"), "输入")
    reaches, barriers = data["reaches"], data["barriers"]
    if not isinstance(reaches, dict) or not 1 <= len(reaches) <= 16:
        raise ValueError("reaches 必须包含 1 至 16 个带权河段")
    if not isinstance(barriers, list) or len(barriers) != len(reaches) - 1:
        raise ValueError("树的边数必须等于河段数减一")
    names = tuple(sorted(identifier(k, "河段名") for k in reaches))
    weights = tuple(whole(reaches[k], 1, f"河段 {k} 的权重") for k in names)
    index = {k: i for i, k in enumerate(names)}
    edges = []
    seen = set()
    for row in barriers:
        fields(row, ("id", "a", "b", "passage", "cost"), "拦阻")
        name = identifier(row["id"], "拦阻名")
        if name in seen:
            raise ValueError(f"重复的拦阻名 {name!r}")
        seen.add(name)
        a, b = identifier(row["a"], "a"), identifier(row["b"], "b")
        if a not in index or b not in index or a == b:
            raise ValueError(f"{name} 的端点无效")
        p = row["passage"]
        if type(p) is int:
            p = Decimal(p)
        if not isinstance(p, Decimal) or not p.is_finite() or not 0 <= p <= 1:
            raise ValueError(f"{name} 的 passage 须在 0 和 1 之间")
        if p != 0 and p.as_tuple().exponent < -12:
            raise ValueError(f"{name} 的 passage 最多支持 12 位小数")
        edges.append(Barrier(name, index[a], index[b], Fraction(p) if p else Fraction(0),
                             whole(row["cost"], 1, f"{name} 的成本")))
    river = River(names, weights, tuple(sorted(edges, key=lambda e: e.name)))
    graph = river.adjacent()
    visited, todo = {0}, [0]
    while todo:
        for child, _ in graph[todo.pop()]:
            if child not in visited:
                visited.add(child)
                todo.append(child)
    if len(visited) != len(names):
        raise ValueError("河段须形成一棵连通无环树")
    return river, whole(data["budget"], 0, "预算")


def report(river, budget, verify):
    score = path_scorer(river)
    exact = optimize(river, budget)
    greedy_mask, trace = greedy(river, budget, score)
    base = river.index(score(0))
    exact_dci = river.index(exact.total)
    greedy_dci = river.index(score(greedy_mask))
    if score(exact.mask) != exact.total or river.cost(exact.mask) > budget:
        raise RuntimeError("最优方案独立复算失败")

    def result(mask, index):
        return {"ids": river.ids(mask), "spent": river.cost(mask),
                "dci": round(float(index), 9), "gain_points": round(float(index - base), 9),
                "dci_exact": str(index), "gain_points_exact": str(index - base)}

    output = {
        "budget": budget, "baseline_dci": round(float(base), 9), "baseline_dci_exact": str(base),
        "exact": result(exact.mask, exact_dci),
        "greedy": result(greedy_mask, greedy_dci),
        "greedy_steps": [{"id": river.edges[i].name, "cost": river.edges[i].cost,
                          "marginal_points": round(float(river.index(gain)), 9),
                          "marginal_points_exact": str(river.index(gain)),
                          "points_per_cost_exact": str(river.index(gain) / river.edges[i].cost),
                          "points_per_cost": round(float(river.index(gain) / river.edges[i].cost), 9)}
                         for i, gain in trace],
        "lost_gain_fraction": (round(float((exact_dci - greedy_dci) / (exact_dci - base)), 9)
                               if exact_dci > base else None),
    }
    output["lost_gain_fraction_exact"] = (str((exact_dci - greedy_dci) / (exact_dci - base))
                                         if exact_dci > base else None)
    if verify:
        oracle, _ = exhaustive(river, budget, score)
        if oracle != exact.total:
            raise RuntimeError("独立枚举复核失败")
        output["oracle_dci_exact"] = str(river.index(oracle))
        output["oracle_dci"] = round(float(river.index(oracle)), 9)
    return output


def main(argv=None):
    cli = argparse.ArgumentParser(description="在预算内优化小型树状河网的结构连通性。")
    cli.add_argument("input", type=Path, help="河段、拦阻与预算 JSON 文件")
    cli.add_argument("--verify", action="store_true", help="额外枚举所有可行子集复核，规模大时较慢")
    cli.add_argument("--curve", action="store_true", help="列出预算上限内最优连通指数上升的全部临界成本")
    args = cli.parse_args(argv)
    try:
        river, budget = read_river(args.input)
        result = report(river, budget, args.verify)
        if args.curve:
            points = []
            for state in budget_curve(river, budget):
                index = river.index(state.total)
                points.append({"minimum_budget": state.cost, "ids": river.ids(state.mask),
                               "dci": round(float(index), 9), "dci_exact": str(index)})
            result["budget_breakpoints"] = points
    except (ValueError, OSError) as e:
        print(f"输入错误：{e}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
