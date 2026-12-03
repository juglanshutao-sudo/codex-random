#!/usr/bin/env python3
"""Room Dividends. Amounts and comparisons are exact, in cents."""
import argparse
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
import json
import math
from pathlib import Path
import sys


def load(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key: {key}")
            obj[key] = value
        return obj
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def instance(obj):
    fields = {"people", "rooms", "values_cents", "total_cents"}
    if not isinstance(obj, dict) or set(obj) != fields:
        raise ValueError("expected people, rooms, values_cents, total_cents")
    people, rooms, bids, rent = (obj[k] for k in ("people", "rooms", "values_cents", "total_cents"))
    for labels in (people, rooms):
        if (not isinstance(labels, list) or not 1 <= len(labels) <= 12
                or any(not isinstance(x, str) or not x.strip() or not x.isprintable() for x in labels)
                or len(set(labels)) != len(labels)):
            raise ValueError("each name list needs 1–12 unique, printable nonempty names")
    n = len(people)
    if (len(rooms) != n or not isinstance(bids, list) or len(bids) != n
            or any(not isinstance(row, list) or len(row) != n
                   or any(type(v) is not int for v in row) for row in bids)):
        raise ValueError("values_cents must be a square integer matrix with one row per person")
    if type(rent) is not int or rent < 0:
        raise ValueError("total_cents must be a nonnegative integer")
    return people, rooms, bids, rent


def matching(bids):
    n = len(bids)

    @lru_cache(None)
    def opt(mask):
        i = mask.bit_count()
        if i == n:
            return 0, 1, ()
        best, count, choice = None, 0, ()
        for j in range(n):
            if mask & (1 << j):
                continue
            tail, ways, suffix = opt(mask | (1 << j))
            val = bids[i][j] + tail
            if best is None or val > best:
                best, count, choice = val, ways, (j,) + suffix
            elif val == best:
                count += ways
        return best, count, choice
    return opt(0)


def price_bounds(bids, assign):
    """D[a][b] is the strongest implied lower bound on price[b]-price[a]."""
    n = len(bids)
    d = [[0] * n for _ in bids]
    for i, a in enumerate(assign):
        d[a] = [v - bids[i][a] for v in bids[i]]
    for k in range(n):
        for a in range(n):
            for b in range(n):
                d[a][b] = max(d[a][b], d[a][k] + d[k][b])
    if any(d[j][j] > 0 for j in range(n)):
        raise ValueError("a trading cycle improves the proposed matching")
    return d


def normalized(base, total):
    shift = Fraction(total - sum(base), len(base))
    return [v + shift for v in base]


def checks(bids, assign, prices):
    rows = []
    for i, a in enumerate(assign):
        own = bids[i][a] - prices[a]
        for b, value in enumerate(bids[i]):
            other = value - prices[b]
            rows.append({"person": i, "room": b, "own_net": str(own),
                         "other_net": str(other), "slack": str(own - other)})
    return rows


def cent_settlement(bids, assign, prices, total, d):
    floor = [math.floor(v) for v in prices]
    residual = total - sum(floor)
    candidates = [j for j, v in enumerate(prices) if v.denominator != 1]
    for raised in combinations(candidates, residual):
        p = floor.copy()
        for j in raised:
            p[j] += 1
        if all(p[b] - p[a] >= bids[i][b] - bids[i][a]
               for i, a in enumerate(assign) for b in range(len(p))):
            return {"status": "payable", "prices_cents": p}
    # A zero-weight round trip fixes the difference at every EF price vector.
    remaining = set(range(len(prices)))
    groups = []
    while remaining:
        a = min(remaining)
        group = sorted(b for b in remaining if d[a][b] + d[b][a] == 0)
        groups.append({"rooms": group, "offsets_cents": [d[a][b] for b in group]})
        remaining.difference_update(group)
    divisor = math.gcd(*(len(g["rooms"]) for g in groups))
    fixed = sum(sum(g["offsets_cents"]) for g in groups)
    if (total - fixed) % divisor:
        return {"status": "impossible_by_congruence", "groups": groups,
                "divisor": divisor, "total_minus_offsets": total - fixed}
    return {"status": "no_adjacent_rounding", "floors_cents": floor,
            "cents_to_add": residual}


def global_settlement(bids, assign, prices, total, d):
    local = cent_settlement(bids, assign, prices, total, d)
    if local["status"] != "no_adjacent_rounding":
        return local
    # Any EF integer solution lies in these bounds: sum the n path inequalities.
    n = len(prices)
    low = [math.ceil(Fraction(total + sum(d[j][i] for j in range(n)), n)) for i in range(n)]
    high = [(total - sum(d[i])) // n for i in range(n)]
    # Search a narrow box near the exact solution first, then the entire domain.
    near_low = [max(l, math.floor(v) - 1) for l, v in zip(low, prices)]
    near_high = [min(h, math.ceil(v) + 1) for h, v in zip(high, prices)]
    stack = [(low, high), (near_low, near_high)]
    nodes = 0
    while stack and nodes < 4096:
        lower, upper = stack.pop()
        nodes += 1
        # Closure propagates every bound, including equality between locked rooms.
        lower = [max(lower[j] + d[j][i] for j in range(n)) for i in range(n)]
        upper = [min(upper[j] - d[i][j] for j in range(n)) for i in range(n)]
        if any(l > h for l, h in zip(lower, upper)) or not sum(lower) <= total <= sum(upper):
            continue
        if sum(lower) == total or sum(upper) == total:
            return {"status": "payable", "prices_cents": lower if sum(lower) == total else upper}
        pivot = max(range(n), key=lambda i: upper[i] - lower[i])
        mid = (lower[pivot] + upper[pivot]) // 2
        left, right = upper.copy(), lower.copy()
        left[pivot], right[pivot] = mid, mid + 1
        halves = [(lower, left), (right, upper)]
        if prices[pivot] <= mid:
            halves.reverse()
        stack.extend(halves)
    return {"status": "search_limit" if stack else "impossible_by_search", "nodes": nodes}


def pricing(bids, assign, total, d, strategy):
    floor = [max(column) for column in zip(*d)]
    if strategy == "baseline":
        return normalized(floor, total), {"strategy": strategy}
    if strategy != "maximin":
        raise ValueError("unknown pricing strategy")
    # For minimum utility t, every feasible price[j] <= cap[j] - t.
    # The cap vector itself satisfies all price differences by closure.
    cap = [min(bids[i][a] - d[j][a] for i, a in enumerate(assign)) for j in range(len(bids))]
    t = Fraction(sum(cap) - total, len(bids))
    return [h - t for h in cap], {"strategy": strategy, "cap_cents": cap, "minimum_net": str(t)}

def solve(obj, strategy="maximin"):
    people, rooms, bids, total = instance(obj)
    value, ways, assign = matching(bids)
    d = price_bounds(bids, assign)
    base = [max(column) for column in zip(*d)]
    prices, objective = pricing(bids, assign, total, d, strategy)
    return {"schema": "room-dividends/2", "objective": objective, "people": people, "rooms": rooms,
            "assignment": list(assign), "welfare_cents": value, "optimal_matchings": ways,
            "prices_cents": list(map(str, prices)), "sum_cents": str(sum(prices)),
            "nonnegative_prices_possible": sum(base) <= total,
            "pairwise": checks(bids, assign, prices),
            "settlement": global_settlement(bids, assign, prices, total, d)}


def same_json(left, right):
    # JSON booleans and floating numbers must not impersonate integer indices or amounts.
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def verify(obj, cert):
    """Verify the EF claim directly with declared bids. No matching search needed for EF."""
    people, rooms, bids, total = instance(obj)
    n = len(people)
    if not isinstance(cert, dict) or cert.get("schema") not in ("room-dividends/1", "room-dividends/2"):
        raise ValueError("unknown certificate schema")
    fields = {"schema","people","rooms","assignment","welfare_cents","optimal_matchings",
              "prices_cents","sum_cents","nonnegative_prices_possible","pairwise","settlement"}
    if cert["schema"] == "room-dividends/2":
        fields.add("objective")
    if set(cert) != fields:
        raise ValueError("certificate fields differ from schema")
    if cert.get("people") != people or cert.get("rooms") != rooms:
        raise ValueError("person/room order differs")
    a = cert.get("assignment")
    if not isinstance(a, list) or any(type(j) is not int for j in a) or sorted(a) != list(range(n)):
        raise ValueError("assignment must be a permutation")
    raw = cert.get("prices_cents")
    if not isinstance(raw, list) or len(raw) != n or any(not isinstance(x, str) for x in raw):
        raise ValueError("prices_cents must be exact rational strings")
    p = list(map(Fraction, raw))
    if sum(p) != total or cert.get("sum_cents") != str(total):
        raise ValueError("rent sum differs from input")
    rows = checks(bids, a, p)
    for row in rows:
        if Fraction(row["slack"]) < 0:
            raise ValueError(f"envy: {people[row['person']]} prefers {rooms[row['room']]}")
    if not same_json(cert.get("pairwise"), rows):
        raise ValueError("pairwise certificate differs from recomputation")
    d = price_bounds(bids, a)
    value = sum(bids[i][j] for i, j in enumerate(a))
    if not same_json(cert.get("welfare_cents"), value) or not same_json(cert.get("optimal_matchings"), matching(bids)[1]):
        raise ValueError("matching summary differs")
    possible = sum(max(c) for c in zip(*d)) <= total
    if cert.get("nonnegative_prices_possible") is not possible:
        raise ValueError("nonnegative-price summary differs")
    if cert["schema"] == "room-dividends/2":
        objective = cert.get("objective")
        if not isinstance(objective, dict):
            raise ValueError("missing pricing objective")
        expected_p, expected_obj = pricing(bids, a, total, d, objective.get("strategy"))
        if p != expected_p or not same_json(objective, expected_obj):
            raise ValueError("pricing objective certificate differs")
        settlement = global_settlement(bids, a, p, total, d)
    else:
        settlement = cent_settlement(bids, a, p, total, d)
    if not same_json(cert.get("settlement"), settlement):
        raise ValueError("cent settlement differs")
    return len(rows)


def money(cents):
    v = Fraction(cents)
    if v.denominator != 1:
        return f"{v} 分"
    sign = "−" if v < 0 else ""
    whole, tail = divmod(abs(v.numerator), 100)
    return f"{sign}{whole}.{tail:02d} 元"


def explain(cert):
    people, rooms = cert["people"], cert["rooms"]
    print(f"总租 {money(cert['sum_cents'])} · 并列最优指派 {cert['optimal_matchings']} 种")
    objective = cert["objective"]
    if objective["strategy"] == "maximin":
        print(f"最差住户的净效用已最大化，为 {money(objective['minimum_net'])}")
    for i, j in enumerate(cert["assignment"]):
        print(f"  {people[i]} → {rooms[j]}   {money(cert['prices_cents'][j])}")
    print("逐对净效用（自己的房间 − 候选房间，单位为分）")
    for row in cert["pairwise"]:
        print(f"  {people[row['person']]} / {rooms[row['room']]}   "
              f"{row['own_net']} − ({row['other_net']}) = {row['slack']}")
    if any(Fraction(v) < 0 for v in cert["prices_cents"]):
        print("负房租表示其他住户向该房住户支付补贴。")
        if cert["nonnegative_prices_possible"]:
            print("如需全非负的精确价格，可选择 --strategy baseline。")
        else:
            print("在此总租下，任何无嫉妒精确价格都需要补贴。")
    settlement = cert["settlement"]
    if settlement["status"] == "payable":
        print("可按整分支付（房间顺序） " + "、".join(map(money, settlement["prices_cents"])))
        if any(v < 0 for v in settlement["prices_cents"]):
            print("整分结算中的负数为该房住户收到的补贴。")
    elif settlement["status"] == "impossible_by_congruence":
        print(f"无法同时整分支付、保持总租和无嫉妒。固定差额扣除后为 "
              f"{settlement['total_minus_offsets']} 分，必须是 {settlement['divisor']} 的倍数。")
    else:
        if settlement["status"] == "impossible_by_search":
            print(f"穷尽全部整分可行区间（{settlement['nodes']} 个搜索节点），无可支付解。")
        else:
            print(f"已检查 {settlement['nodes']} 个搜索节点，整分可行性仍未判定。")


def main():
    parser = argparse.ArgumentParser(description="精确分租与无嫉妒证书（输入单位：分）")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("solve", help="求解；默认输出中文解释")
    s.add_argument("input")
    s.add_argument("--strategy", choices=("baseline", "maximin"), default="maximin",
                   help="基准价或最大化最差住户净效用（默认）")
    s.add_argument("--json", action="store_true", help="向标准输出写出完整 JSON 证书")
    v = sub.add_parser("verify", help="据原始输入逐对复算已保存的证书")
    v.add_argument("input")
    v.add_argument("certificate")
    args = parser.parse_args()
    try:
        obj = load(args.input)
        if args.command == "solve":
            cert = solve(obj, args.strategy)
            if args.json:
                print(json.dumps(cert, ensure_ascii=False, indent=2))
            else:
                explain(cert)
        else:
            count = verify(obj, load(args.certificate))
            print(f"PASS · {count} 个净效用不等式、总租与结算信息均通过")
    except (ValueError, OSError, ZeroDivisionError) as err:
        print(f"错误 · {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
