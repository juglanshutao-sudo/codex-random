"""分母封顶的单位分数：限定长度的最短展开与逐步贪心。"""
import argparse
import csv
import json
from fractions import Fraction
from itertools import accumulate
from math import gcd, lcm
from pathlib import Path


def validate(cap, terms):
    if not 2 <= cap <= 40 or not 1 <= terms <= 4:
        raise ValueError("实验范围要求 2 ≤ D ≤ 40 且 1 ≤ K ≤ 4")


def targets(max_b):
    if not 2 <= max_b <= 24:
        raise ValueError("扫描范围要求 2 ≤ b 上限 ≤ 24")
    for b in range(2, max_b + 1):
        for a in range(1, b):
            if gcd(a, b) == 1:
                yield Fraction(a, b)


def trace(q, ds):
    steps = []
    remaining = q
    for d in ds:
        before = remaining
        remaining -= Fraction(1, d)
        steps.append(dict(before=str(before), d=d, after=str(remaining)))
    return steps


def greedy(q, cap, terms):
    remaining = q
    chosen = []
    while remaining and len(chosen) < terms:
        d = (remaining.denominator + remaining.numerator - 1) // remaining.numerator
        if d > cap:
            break
        chosen.append(d)
        remaining -= Fraction(1, d)
    status = "found"
    next_d = None
    if remaining:
        next_d = (remaining.denominator + remaining.numerator - 1) // remaining.numerator
        status = "K_exhausted" if len(chosen) == terms else "D_exceeded"
    return dict(status=status, ds=chosen, steps=trace(q, chosen),
                remaining=str(remaining), next_d=next_d)


def shortest(q, cap, terms):
    scale = lcm(q.denominator, *range(2, cap + 1))
    units = [0, 0] + [scale // d for d in range(2, cap + 1)]
    prefix = list(accumulate(units))
    layers = []

    def search(remaining, start, slots):
        layer["nodes"] += 1
        if cap - start + 1 < slots:
            layer["too_few"] += 1
            return None
        maximum = prefix[start + slots - 1] - prefix[start - 1]
        minimum = prefix[cap] - prefix[cap - slots]
        if not minimum <= remaining <= maximum:
            layer["outside_sum_bounds"] += 1
            return None
        if slots == 1:
            d, residue = divmod(scale, remaining)
            return [d] if residue == 0 and start <= d <= cap else None
        # Following terms are positive and strictly smaller than the first.
        first = max(start, scale // remaining + 1)
        last = min(cap - slots + 1, (scale * slots - 1) // remaining)
        for d in range(first, last + 1):
            tail = search(remaining - units[d], d + 1, slots - 1)
            if tail is not None:
                return [d] + tail
        return None

    for size in range(1, terms + 1):
        layer = dict(size=size, nodes=0, too_few=0, outside_sum_bounds=0)
        layers.append(layer)
        ds = search(q.numerator * (scale // q.denominator), 2, size)
        layer["outcome"] = "found" if ds else "exhausted"
        if ds:
            return dict(status="shortest", ds=ds, steps=trace(q, ds), layers=layers)
    return dict(status="none_within_K", ds=[], steps=[], layers=layers)


def solve(q, cap, terms):
    validate(cap, terms)
    if not 0 < q < 1 or q.denominator > 24:
        raise ValueError("请输入约分后分母 ≤ 24 的正真分数")
    return dict(q=str(q), D=cap, K=terms, greedy=greedy(q, cap, terms),
                exact=shortest(q, cap, terms))


def scan(caps, terms, max_b):
    if not caps or caps != sorted(set(caps)):
        raise ValueError("D 序列须严格递增且非空")
    for d in caps:
        validate(d, terms)
    fractions = list(targets(max_b))
    rows, flips, summaries = [], [], []
    previous = {}
    for cap in caps:
        successes = greedy_successes = 0
        misses = []
        for q in fractions:
            result = solve(q, cap, terms)
            exact, greedy_run = result["exact"], result["greedy"]
            size = len(exact["ds"]) or None
            greedy_ok = greedy_run["status"] == "found"
            if size and not greedy_ok:
                misses.append(str(q))
            successes += bool(size)
            greedy_successes += greedy_ok
            rows.append(dict(q=str(q), D=cap, K=terms, shortest=size,
                             exact_ds=" ".join(map(str, exact["ds"])),
                             greedy_status=greedy_run["status"],
                             greedy_ds=" ".join(map(str, greedy_run["ds"]))))
            if q in previous:
                old_d, old_size, old_greedy = previous[q]
                if old_size != size or greedy_ok != old_greedy:
                    flips.append(dict(q=str(q), from_D=old_d, to_D=cap,
                                      before_size=old_size, after_size=size,
                                      before_greedy=old_greedy, after_greedy=greedy_ok))
            previous[q] = (cap, size, greedy_ok)
        summaries.append(dict(D=cap, n=len(fractions), exact=successes,
                              greedy=greedy_successes, gap=len(misses),
                              first_by_b_then_a=next(iter(misses), None)))
    return summaries, rows, flips


def write_csv(path, rows, columns):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def show(result):
    print(f"目标 {result['q']}　2 ≤ d ≤ {result['D']}　最多 {result['K']} 项")
    for title, run in (("贪心", result["greedy"]), ("最短搜索", result["exact"])):
        print(title)
        for s in run["steps"]:
            print(f"  {s['before']} − 1/{s['d']} = {s['after']}")
        if run["status"] == "D_exceeded":
            print(f"  需要分母 {run['next_d']}，已超过上限。")
        elif run["status"] == "K_exhausted":
            print(f"  项数已用尽，余数 {run['remaining']}。")
        elif run["status"] == "none_within_K":
            print("  在给定 D、K 内没有表示。")
    for layer in result["exact"]["layers"]:
        verdict = "找到见证" if layer["outcome"] == "found" else "已穷尽"
        print(f"  恰 {layer['size']} 项，访问 {layer['nodes']} 个节点，{verdict}。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    single = commands.add_parser("solve", help="逐步求解一个正真分数")
    single.add_argument("fraction")
    single.add_argument("--cap", type=int, default=6)
    single.add_argument("--terms", type=int, default=2)
    single.add_argument("--json", action="store_true")
    batch = commands.add_parser("scan", help="逐分数比较不同分母上限")
    batch.add_argument("--caps", type=int, nargs="+", default=[6, 12, 24, 40])
    batch.add_argument("--terms", type=int, default=4)
    batch.add_argument("--max-b", type=int, default=24)
    batch.add_argument("--out", type=Path, help="写出配对结果和翻转 CSV 的目录")
    args = parser.parse_args()
    try:
        if args.action == "solve":
            result = solve(Fraction(args.fraction), args.cap, args.terms)
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                show(result)
            return
        summary, rows, flips = scan(args.caps, args.terms, args.max_b)
        print("D  样本  精确成功  贪心成功  仅精确成功  差值(百分点)  首个反例(按 b,a)")
        for s in summary:
            print(f"{s['D']:>2}  {s['n']:>4}  {s['exact']:>8}  {s['greedy']:>8}  "
                  f"{s['gap']:>10}  {100*s['gap']/s['n']:>12.2f}  {s['first_by_b_then_a'] or '无'}")
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            write_csv(args.out / "pairs.csv", rows, list(rows[0]))
            write_csv(args.out / "flips.csv", flips,
                      ["q", "from_D", "to_D", "before_size", "after_size", "before_greedy", "after_greedy"])
    except (ValueError, ZeroDivisionError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
