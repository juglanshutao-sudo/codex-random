"""Exact shape of radix expansions and reproducible arithmetic-event accounting."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ARMS = ("raw", "walk", "order")


def euclid(a, b, cost):
    while b:
        cost["gcd_mod"] += 1
        a, b = b, a % b
    return a


def reduce_fraction(a, q, cost):
    common = euclid(abs(a), abs(q), cost)
    cost["divide"] += 2
    return a * (1 if q > 0 else -1) // common, abs(q) // common


def strip(q, base, cost):
    prefix = 0
    while q != 1:
        common = euclid(q, base, cost)
        if common == 1:
            break
        cost["divide"] += 1
        q //= common
        prefix += 1
    return prefix, q


def factor(n, cost):
    primes = []
    p = 2
    while p * p <= n:
        power = 0
        while True:
            cost["trial_mod"] += 1
            if n % p:
                break
            n //= p
            cost["divide"] += 1
            power += 1
        if power:
            primes.append((p, power))
        p = 3 if p == 2 else p + 2
    if n > 1:
        primes.append((n, 1))
    return primes


def modpower(base, exponent, modulus, cost):
    value = 1
    while exponent:
        if exponent % 2:
            value = value * base % modulus
            cost["modmul"] += 1
        exponent //= 2
        if exponent:
            base = base * base % modulus
            cost["modmul"] += 1
    return value % modulus if modulus == 1 else value


def modpower_with_halvings(base, exponent, modulus, cost):
    # The right-to-left loop consumes one binary digit per pass.
    cost["exponent_halvings"] += exponent.bit_length()
    return modpower(base, exponent, modulus, cost)


def multiplicative_order(base, m, cost, power_fn):
    phi = m
    for p, _ in factor(m, cost):
        phi = phi // p * (p - 1)
        cost.update(("divide", "multiply"))
    d = phi
    for p, power in factor(phi, cost):
        for _ in range(power):
            cost["divide"] += 1
            if power_fn(base, d // p, m, cost) != 1:
                break
            d //= p
            cost["divide"] += 1
    return d


def walking_order(base, m, cost):
    value, period = 1, 0
    while True:
        value = value * base % m
        cost["modmul"] += 1
        period += 1
        if value == 1:
            return period


def raw_shape(a, q, base, cost):
    seen = {}
    value = abs(a) % q
    cost["initial_mod"] += 1
    pos = 0
    while value:
        cost["table_read"] += 1
        if value in seen:
            return seen[value], pos - seen[value]
        seen[value] = pos
        cost["table_write"] += 1
        cost["modmul"] += 1
        value = value * base % q
        pos += 1
    return pos, 0


def certificate(base, a, q, prefix, m, d, cost, power_fn):
    entry = abs(a) * power_fn(base, prefix, q, cost) % q
    cost["modmul"] += 1
    closure = entry * power_fn(base, d, q, cost) % q
    cost["modmul"] += 1
    reduced = []
    if m > 1:
        for p, _ in factor(d, cost):
            cost["divide"] += 1
            reduced.append([p, power_fn(base, d // p, m, cost)])
    return {"entry": entry, "return": closure, "m": m,
            "order_residue": power_fn(base, d, m, cost) if m > 1 else None,
            "proper_powers": reduced}


def solve(query, policy, caches, power_fn):
    base, num, den = (query[k] for k in ("base", "num", "den"))
    if any(type(x) is not int for x in (base, num, den)):
        raise ValueError("base、num、den 须为 JSON 整数")
    if not 2 <= base <= 36 or not 1 <= abs(den) <= 100000 or abs(num) > 10**18:
        raise ValueError("范围为 2≤base≤36，1≤|den|≤100000，|num|≤10^18")
    shared = Counter()
    a, q = reduce_fraction(num, den, shared)
    raw = shared.copy()
    original = raw_shape(a, q, base, raw)
    prefix, m = strip(q, base, shared)
    ledger = {"raw": raw}
    periods = []
    hits = {}
    for name in ("walk", "order"):
        c = ledger[name] = shared.copy()
        cache = caches[name]
        key = base, m
        hit = False
        if m == 1:
            d = 0
        else:
            if policy == "shared":
                c["cache_read"] += 1
                hit = key in cache
            if hit:
                d = cache[key]
            else:
                d = walking_order(base, m, c) if name == "walk" else multiplicative_order(base, m, c, power_fn)
                if policy == "shared":
                    cache[key] = d
                    c["cache_write"] += 1
        periods.append(d)
        hits[name] = hit
    audit = Counter()
    witness = certificate(base, a, q, prefix, m, periods[-1], audit, power_fn)
    ok = (original == (prefix, periods[0]) == (prefix, periods[1])
          and witness["entry"] == witness["return"]
          and ((witness["entry"] == 0 and periods[-1] == 0) if m == 1 else
               (witness["order_residue"] == 1 and all(r != 1 for _, r in witness["proper_powers"]))))
    return {"query": {"base": base, "num": num, "den": den}, "reduced": [a, q],
            "prefix": prefix, "period": periods[-1], "terminates": m == 1,
            "certificate": witness, "agreement": ok, "cost": ledger,
            "audit_cost": audit, "cache_hits": hits}


def run(queries, policy, model="unit"):
    if policy not in ("none", "shared") or model not in ("unit", "halvings"):
        raise ValueError("未知的缓存策略或计量模型")
    power_fn = modpower if model == "unit" else modpower_with_halvings
    caches = {arm: {} for arm in ("walk", "order")}
    totals = {arm: Counter() for arm in ARMS}
    rows, flips = [], []
    last = 0
    for index, query in enumerate(queries, 1):
        try:
            row = solve(query, policy, caches, power_fn)
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"第 {index} 个查询无效：{exc}") from exc
        for arm in ARMS:
            totals[arm].update(row["cost"][arm])
        row["cumulative"] = {k: sum(v.values()) for k, v in totals.items()}
        delta = row["cumulative"]["order"] - row["cumulative"]["walk"]
        sign = (delta > 0) - (delta < 0)
        if sign and last and last != sign:
            flips.append(index)
        if sign:
            last = sign
        rows.append(row)
    if not rows:
        raise ValueError("需要至少一个查询")
    result = {"policy": policy, "count": len(rows), "agreements": sum(r["agreement"] for r in rows),
            "first_query": rows[0]["cumulative"], "total": rows[-1]["cumulative"],
            "total_by_event": totals, "sign_reversals": flips, "rows": rows}
    if model != "unit":
        result["model"] = model
    return result


def main():
    parser = argparse.ArgumentParser(description="基数余环台 · 精确有理数展开结构与算术成本")
    parser.add_argument("input", help="包含查询数组的 JSON 文件，或 - 读取标准输入")
    parser.add_argument("--cache", choices=("none", "shared"), default="shared", help="两种互素余分母算法的缓存策略")
    parser.add_argument("--model", choices=("unit", "halvings"), default="unit",
                        help="unit 采用预登记计量；halvings 额外按指数折半次数收费")
    args = parser.parse_args()
    try:
        data = json.loads(sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("顶层须为数组")
        result = run(data, args.cache, args.model)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"输入错误：{exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["agreements"] == result["count"] else 1


if __name__ == "__main__":
    sys.exit(main())
