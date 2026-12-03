"""Exact, ordered, balanced integer transportation experiments (standard library)."""
import argparse
import json
from itertools import combinations
from pathlib import Path
import sys


def parse_case(data):
    if not isinstance(data, dict) or set(data) != {"costs", "supply", "demand"}:
        raise ValueError("需要且仅需 costs、supply、demand 三个字段")
    a, b = data["supply"], data["demand"]
    for label, v in (("supply", a), ("demand", b)):
        if not isinstance(v, list) or not 1 <= len(v) <= 4:
            raise ValueError(f"{label} 长度必须在 1 到 4 之间")
        if any(type(x) is not int or x < 0 for x in v):
            raise ValueError(f"{label} 每项必须是非负整数")
    if sum(a) != sum(b) or sum(a) > 12:
        raise ValueError("供需总量须相等且不超过 12")
    costs = data["costs"]
    if not isinstance(costs, list) or len(costs) != len(a):
        raise ValueError("费用行数须与供给长度一致")
    if any(not isinstance(row, list) or len(row) != len(b) or
           any(type(x) is not int for x in row) for row in costs):
        raise ValueError("费用矩阵须为整数，列数须与需求长度一致")
    return tuple(map(tuple, costs)), tuple(a), tuple(b)


def bounded_rows(total, caps):
    if len(caps) == 1:
        if total <= caps[0]:
            yield (total,)
        return
    for x in range(max(0, total - sum(caps[1:])), min(caps[0], total) + 1):
        for tail in bounded_rows(total - x, caps[1:]):
            yield (x,) + tail


def plans(a, b):
    if len(a) == 1:
        yield (b,)
        return
    for row in bounded_rows(a[0], b):
        remaining = tuple(v - x for v, x in zip(b, row))
        for tail in plans(a[1:], remaining):
            yield (row,) + tail


def northwest(a, b):
    supply, demand = list(a), list(b)
    table = [[0] * len(b) for _ in a]
    i = j = 0
    while i < len(a) and j < len(b):
        units = min(supply[i], demand[j])
        table[i][j] = units
        supply[i] -= units
        demand[j] -= units
        if supply[i] == 0:
            i += 1
        if demand[j] == 0:
            j += 1
    return tuple(map(tuple, table))


def price(costs, x):
    return sum(c * n for row, alloc in zip(costs, x) for c, n in zip(row, alloc))


def rectangles(costs):
    for i, k in combinations(range(len(costs)), 2):
        for j, l in combinations(range(len(costs[0])), 2):
            delta = costs[i][j] + costs[k][l] - costs[i][l] - costs[k][j]
            yield i, k, j, l, delta


def optimal_dual(costs, x):
    """Shortest-path difference constraints with tight reverse arcs on positive cells."""
    rows, cols = len(costs), len(costs[0])
    edges = []
    for i, row in enumerate(costs):
        for j, c in enumerate(row):
            edges.append((i, rows + j, c))
            if x[i][j]:
                edges.append((rows + j, i, -c))
    dist = [0] * (rows + cols)
    for _ in range(rows + cols - 1):
        for start, end, length in edges:
            dist[end] = min(dist[end], dist[start] + length)
    if any(dist[end] > dist[start] + length for start, end, length in edges):
        raise ValueError("方案的残量网络存在负循环")
    return [-v for v in dist[:rows]], dist[rows:]


def cycle_path(costs, start, optimum):
    """Decompose optimum−start into signed simple cycles on rows and columns."""
    m, n = len(costs), len(costs[0])
    table = [list(row) for row in start]
    steps = []
    while table != [list(row) for row in optimum]:
        arcs = [[] for _ in range(m+n)]
        for i in range(m):
            for j in range(n):
                diff = optimum[i][j] - table[i][j]
                if diff > 0:
                    arcs[i].append(m+j)
                elif diff < 0:
                    arcs[m+j].append(i)
        # Balance ensures an outgoing edge at every vertex reached.
        vertex = next(k for k, edges in enumerate(arcs) if edges)
        path, seen = [], {}
        while vertex not in seen:
            seen[vertex] = len(path)
            path.append(vertex)
            vertex = arcs[vertex][0]
        cycle = path[seen[vertex]:]
        cells = []
        for u, v in zip(cycle, cycle[1:]+cycle[:1]):
            cells.append((u, v-m, 1) if u<m else (v, u-m, -1))
        units = min(abs(optimum[i][j] - table[i][j]) for i,j,_ in cells)
        before = price(costs, table)
        for i,j,change in cells:
            table[i][j] += change*units
        after = price(costs, table)
        if after > before:
            raise ArithmeticError("positive-cost cycle can be reversed from alleged optimum")
        steps.append({"cells": [{"row":i,"col":j,"change_per_unit":d} for i,j,d in cells],
                      "units":units, "cost_before":before, "cost_after":after})
    return steps


def analyze(costs, a, b):
    nw = northwest(a, b)
    best_cost, best, count, optimum_count = None, None, 0, 0
    for table in plans(a, b):
        count += 1
        value = price(costs, table)
        if best_cost is None or value < best_cost:
            best, best_cost, optimum_count = table, value, 1
        elif best_cost == value:
            optimum_count += 1
    witnesses, savings, deltas = [], [], []
    for i, k, j, l, delta in rectangles(costs):
        if k == i + 1 and l == j + 1:
            deltas.append({"rows": [i, k], "cols": [j, l], "delta": delta})
            if delta > 0:
                wa = [int(r in (i, k)) for r in range(len(a))]
                wb = [int(c in (j, l)) for c in range(len(b))]
                w_nw = northwest(wa, wb)
                w_opt = min(plans(wa, wb), key=lambda x: price(costs, x))
                witnesses.append({"supply": wa, "demand": wb, "nw": w_nw, "optimum": w_opt,
                                  "gap": price(costs, w_nw) - price(costs, w_opt)})
        units = min(nw[i][j], nw[k][l])
        if delta > 0 and units:
            savings.append({"rows": [i, k], "cols": [j, l], "units": units,
                            "delta": delta, "saving": units * delta})
    u, v = optimal_dual(costs, best)
    dual = sum(s * potential for s, potential in zip(a, u))
    dual += sum(d * potential for d, potential in zip(b, v))
    return {"input": {"costs": costs, "supply": a, "demand": b},
            "all_margins_monge": not witnesses, "adjacent_deltas": deltas,
            "sparse_witnesses": witnesses, "northwest": {"table": nw, "cost": price(costs, nw)},
            "optimum": {"table": best, "cost": best_cost, "equal_best_tables": optimum_count},
            "dual": {"row": u, "col": v, "value": dual}, "feasible_tables": count,
            "gap": price(costs, nw) - best_cost, "improving_rectangles": savings,
            "cycle_path": cycle_path(costs, nw, best)}


def main():
    parser = argparse.ArgumentParser(description="四格运费实验场：固定行列顺序的精确运输比较")
    parser.add_argument("case", type=Path, help="JSON 文件，含 costs、supply、demand")
    parser.add_argument("--supply", nargs="+", type=int, help="覆盖输入的供给向量")
    parser.add_argument("--demand", nargs="+", type=int, help="覆盖输入的需求向量")
    args = parser.parse_args()
    try:
        data = json.loads(args.case.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("顶层须为 JSON 对象")
        for name in ("supply", "demand"):
            if getattr(args, name) is not None:
                data[name] = getattr(args, name)
        result = analyze(*parse_case(data))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        parser.exit(2, f"输入错误：{exc}\n")


if __name__ == "__main__":
    main()
