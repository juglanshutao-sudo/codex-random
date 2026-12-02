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


def solve(obj):
    people, rooms, bids, total = instance(obj)
    value, ways, assign = matching(bids)
    d = price_bounds(bids, assign)
    base = [max(column) for column in zip(*d)]
    prices = normalized(base, total)
    return {"schema": "room-dividends/1", "people": people, "rooms": rooms,
            "assignment": list(assign), "welfare_cents": value, "optimal_matchings": ways,
            "prices_cents": list(map(str, prices)), "sum_cents": str(sum(prices)),
            "nonnegative_prices_possible": sum(base) <= total,
            "pairwise": checks(bids, assign, prices),
            "settlement": cent_settlement(bids, assign, prices, total, d)}


def verify(obj, cert):
    """Verify the EF claim directly with declared bids. No matching search needed for EF."""
    people, rooms, bids, total = instance(obj)
    n = len(people)
    if not isinstance(cert, dict) or cert.get("schema") != "room-dividends/1":
        raise ValueError("unknown certificate schema")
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
    if cert.get("pairwise") != rows:
        raise ValueError("pairwise certificate differs from recomputation")
    d = price_bounds(bids, a)
    value = sum(bids[i][j] for i, j in enumerate(a))
    if cert.get("welfare_cents") != value or cert.get("optimal_matchings") != matching(bids)[1]:
        raise ValueError("matching summary differs")
    possible = sum(max(c) for c in zip(*d)) <= total
    if cert.get("nonnegative_prices_possible") is not possible:
        raise ValueError("nonnegative-price summary differs")
    if cert.get("settlement") != cent_settlement(bids, a, p, total, d):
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
    for i, j in enumerate(cert["assignment"]):
        print(f"  {people[i]} → {rooms[j]}   {money(cert['prices_cents'][j])}")
    print("逐对净效用（自己的房间 − 候选房间，单位为分）")
    for row in cert["pairwise"]:
        print(f"  {people[row['person']]} / {rooms[row['room']]}   "
              f"{row['own_net']} − ({row['other_net']}) = {row['slack']}")
    if any(Fraction(v) < 0 for v in cert["prices_cents"]):
        print("负房租表示其他住户向该房住户支付补贴。")
    settlement = cert["settlement"]
    if settlement["status"] == "payable":
        print("可按整分支付（房间顺序） " + "、".join(map(money, settlement["prices_cents"])))
    elif settlement["status"] == "impossible_by_congruence":
        print(f"无法同时整分支付、保持总租和无嫉妒。固定差额扣除后为 "
              f"{settlement['total_minus_offsets']} 分，必须是 {settlement['divisor']} 的倍数。")
    else:
        print("逐房间向上或向下取整均无法满足约束。更远的整分价格仍可能可行。")


def main():
    parser = argparse.ArgumentParser(description="精确分租与无嫉妒证书（输入单位：分）")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("solve", help="求解；默认输出中文解释")
    s.add_argument("input")
    s.add_argument("--json", action="store_true", help="向标准输出写出完整 JSON 证书")
    v = sub.add_parser("verify", help="据原始输入逐对复算已保存的证书")
    v.add_argument("input")
    v.add_argument("certificate")
    args = parser.parse_args()
    try:
        obj = load(args.input)
        if args.command == "solve":
            cert = solve(obj)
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
