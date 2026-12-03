"""Exact audits of finite uniform lotteries over quota-feasible committees."""
import argparse
import json
from fractions import Fraction
from itertools import combinations, combinations_with_replacement
from math import comb
from pathlib import Path

from continuous import bound

MAX_PANELS = 100_000
MAX_BOOKS = 200_000
MAX_TICKETS = 64
MAX_WORK = 30_000_000


def integer(value):
    return type(value) is int


def labels(values):
    return (isinstance(values, list)
            and all(isinstance(x, str) and x.strip() for x in values)
            and len(set(values)) == len(values))


def feasible(data):
    if not isinstance(data, dict) or set(data) != {"title", "people", "seats", "quotas"}:
        raise ValueError("输入须恰含 title、people、seats、quotas")
    if not isinstance(data["title"], str) or not data["title"].strip():
        raise ValueError("title 须为非空字符串")
    people, seats, quotas = data["people"], data["seats"], data["quotas"]
    if not isinstance(people, list) or not people:
        raise ValueError("people 须为非空数组")
    for person in people:
        if not isinstance(person, dict) or set(person) != {"id", "tags"} or not labels(person["tags"]):
            raise ValueError("每人须有 id 和不重复的 tags 数组")
    ids = [person["id"] for person in people]
    if not labels(ids):
        raise ValueError("id 须为互不重复的非空字符串")
    if not integer(seats) or not 1 <= seats <= len(ids):
        raise ValueError("席位数须为 1 到名册人数之间的整数")
    if not isinstance(quotas, list):
        raise ValueError("quotas 须为数组")
    rows = sorted(people, key=lambda row: row["id"])
    groups = []
    for rule in quotas:
        if not isinstance(rule, dict) or set(rule) != {"all", "min", "max"}:
            raise ValueError("配额须恰含 all、min、max")
        if not labels(rule["all"]) or not rule["all"]:
            raise ValueError("all 须包含一个或多个不同标签")
        lo, hi = rule["min"], rule["max"]
        if not integer(lo) or not integer(hi) or not 0 <= lo <= hi <= seats:
            raise ValueError("配额须满足 0 ≤ min ≤ max ≤ seats，且均为整数")
        match = {i for i, row in enumerate(rows) if set(rule["all"]).issubset(row["tags"])}
        groups.append((match, lo, hi))
    if comb(len(rows), seats) > MAX_PANELS:
        raise ValueError(f"候选委员会超过 {MAX_PANELS} 个，缩小名册或修改席数")
    panels = [p for p in combinations(range(len(rows)), seats)
              if all(lo <= len(group.intersection(p)) <= hi for group, lo, hi in groups)]
    return [row["id"] for row in rows], panels


def objective(counts):
    # The second criterion reduces squared deviations at a fixed total count.
    return min(counts), -sum(x*x for x in counts)


def counts_for(panels, weights, n):
    counts = [0] * n
    for panel, weight in zip(panels, weights, strict=True):
        for member in panel:
            counts[member] += weight
    return counts


def metrics(ids, panels, weights):
    denominator = sum(weights)
    counts = counts_for(panels, weights, len(ids))
    return {"denominator": denominator, "weights": list(weights),
            "support": sum(w > 0 for w in weights),
            "counts": dict(zip(ids, counts, strict=True)),
            "marginals": {key: str(Fraction(c, denominator)) for key, c in zip(ids, counts, strict=True)},
            "minimum": str(Fraction(min(counts), denominator)),
            "least": [key for key, c in zip(ids, counts, strict=True) if c == min(counts)]}


def repair(panels, weights, n):
    weights = weights.copy()
    counts = counts_for(panels, weights, n)
    swaps = 0
    while True:
        best = objective(counts)
        move = None
        for old, weight in enumerate(weights):
            if not weight:
                continue
            for new, other_panel in enumerate(panels):
                if old == new:
                    continue
                candidate = counts.copy()
                for member in panels[old]:
                    candidate[member] -= 1
                for member in other_panel:
                    candidate[member] += 1
                score = objective(candidate)
                if score > best:
                    best, move = score, (old, new, candidate)
        if move is None:
            return weights, swaps
        old, new, counts = move
        weights[old] -= 1
        weights[new] += 1
        swaps += 1


def audit(data, budget):
    if not integer(budget) or not 1 <= budget <= MAX_TICKETS:
        raise ValueError(f"票数须为 1 到 {MAX_TICKETS} 之间的整数")
    ids, panels = feasible(data)
    result = {"schema_version":3, "title": data["title"], "budget": budget, "seats": data["seats"],
              "ids": ids, "panels": [[ids[i] for i in p] for p in panels]}
    if not panels:
        return dict(result, status="infeasible")
    m, n = len(panels), len(ids)
    books = comb(budget+m-1, budget)
    if books > MAX_BOOKS or books * (budget * data["seats"] + n + m) > MAX_WORK:
        raise ValueError(f"精确搜索超限：{m} 个合格委员会、{books} 种票册；请减小票数或可行集")
    uniform = metrics(ids, panels, [1]*m)
    q, r = divmod(budget, m)
    rounded = [q + int(i < r) for i in range(m)]
    repaired, swaps = repair(panels, rounded, n)
    best_score = None
    primary_optima = 0
    for book in combinations_with_replacement(range(m), budget):
        counts = [0] * n
        for j in book:
            for member in panels[j]:
                counts[member] += 1
        score = objective(counts)
        if best_score is None or score[0] > best_score[0]:
            primary_optima = 0
        if best_score is None or score[0] >= best_score[0]:
            primary_optima += 1
        if best_score is None or score > best_score:
            best_score, best_book = score, book
    optimum = [0]*m
    for j in best_book:
        optimum[j] += 1
    return dict(result, status="ok", books=books, maximin_books=primary_optima,
                structural_zero=[key for key in ids if uniform["counts"][key] == 0],
                uniform=uniform, rounded=metrics(ids, panels, rounded),
                repaired=metrics(ids, panels, repaired), swaps=swaps,
                optimal=metrics(ids, panels, optimum), continuous=bound(ids,panels,optimum))


def pretty(row):
    print(f'{row["title"]}  ·  {row["budget"]} 张等概率票  ·  {row["seats"]} 席')
    if row["status"] == "infeasible":
        print("没有满足全部配额的委员会，抽签分布未定义。")
        return
    print(f'{len(row["panels"])} 个合格委员会，检查 {row["books"]} 种票册；'
          f'{row["maximin_books"]} 种达到最优最低机会。')
    print("成员\t委员会等概率\t均摊取整\t单票修补\t精确最优")
    for person in row["ids"]:
        print("\t".join([person] + [row[key]["marginals"][person]
                                    for key in ("uniform", "rounded", "repaired", "optimal")]))
    print("最低\t" + "\t".join(row[k]["minimum"] for k in ("uniform", "rounded", "repaired", "optimal")))
    c = row["continuous"]
    print(f'有限票册最低机会 {row["optimal"]["minimum"]}，连续机会区间 [{c["lower"]}, {c["upper"]}]，'
          f'整数票数损失 [{c["loss_lower"]}, {c["loss_upper"]}]。')
    print("上下界相合，连续最优已证。" if c["status"] == "exact" else "上下界尚有间距。")
    first = 1
    print("最优票册（均匀抽一个编号）")
    for members, copies in zip(row["panels"], row["optimal"]["weights"], strict=True):
        if copies:
            print(f'  {first}–{first+copies-1}  {", ".join(members)}')
            first += copies
    if row["structural_zero"]:
        print("无任何合格委员会可接纳：" + "、".join(row["structural_zero"]))


def main():
    parser = argparse.ArgumentParser(description="枚举合格委员会，审计固定张数票册的最低个人入选机会")
    parser.add_argument("case", nargs="?", type=Path, default=Path(__file__).with_name("examples")/"crossing.json",
                        help="名册和配额 JSON；默认使用四人交叉配额")
    parser.add_argument("-b", "--tickets", type=int, default=2, help="票册张数，默认 2")
    parser.add_argument("--json", action="store_true", help="输出每种机制的票重及逐人分子分母")
    args = parser.parse_args()
    try:
        row = audit(json.loads(args.case.read_text(encoding="utf-8")), args.tickets)
    except (ValueError, OSError) as error:
        parser.exit(2, f"输入或搜索规模有误：{error}\n")
    if args.json:
        print(json.dumps(row, ensure_ascii=False, indent=2))
    else:
        pretty(row)


if __name__ == "__main__":
    main()
