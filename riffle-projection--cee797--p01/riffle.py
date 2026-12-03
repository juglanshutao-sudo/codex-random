"""Exact forward GSR shuffle laboratory. Run python3 riffle.py --help."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import permutations
import json
from math import comb, factorial
from pathlib import Path


MAX_CARDS = 9
MAX_ROUNDS = 64


def inverse_descents(order):
    positions = [0] * len(order)
    for i, card in enumerate(order):
        positions[card] = i
    return sum(x > y for x, y in zip(positions, positions[1:]))


def seats(n, players, rule):
    if rule == "round":
        return tuple(i % players for i in range(n))
    base, extra = divmod(n, players)
    return tuple(i for i in range(players) for _ in range(base + (i < extra)))


def hand_key(colors, recipients, players, focus):
    counts = [0] * players
    for color, person in zip(colors, recipients):
        counts[person] += color == focus
    return ",".join(map(str, counts))


def histogram(deck, focus, players, rules):
    n = len(deck)
    labeled = Counter()
    exemplars = {}
    colors = defaultdict(Counter)
    for order in permutations(range(n)):
        d = inverse_descents(order)
        labeled[d] += 1
        exemplars.setdefault(d, "".join(map(str, order)))
        color_order = "".join(deck[i] for i in order)
        colors[color_order][d] += 1
    layers = {"colors": colors}
    for rule in rules:
        recipients = seats(n, players, rule)
        hands = defaultdict(Counter)
        for color_order, counts in colors.items():
            key = hand_key(color_order, recipients, players, focus)
            hands[key].update(counts)
        layers["hands_"+rule] = hands
    return labeled, exemplars, layers


def evaluate(entries, total, denom):
    """Entries contain outcome, multiplicity, per-outcome numerator and uniform fibers."""
    rows = []
    diff_sum = 0
    total_weight = total_fibers = 0
    worst = None
    for name, mult, weight, fibers in entries:
        delta = weight * total - fibers * denom
        diff_sum += mult * abs(delta)
        total_weight += mult * weight
        total_fibers += mult * fibers
        rows.append({"outcome": name, "multiplicity": mult, "shuffle_weight": weight,
                     "uniform_fibers": fibers})
        if worst is None or abs(delta) > abs(worst[1]):
            worst = (name, delta)
    assert (total_weight, total_fibers) == (denom, total)
    return {"tv": str(Fraction(diff_sum, 2 * denom * total)),
            "worst": {"outcome": worst[0], "shuffle_minus_uniform": str(Fraction(worst[1], denom * total))},
            "masses": rows}


def experiment(deck, focus="R", players=2, rules=("block", "round"), rounds=5, tolerance=Fraction(1,10)):
    n = len(deck)
    if not 1 <= n <= MAX_CARDS:
        raise ValueError(f"牌数需在 1 到 {MAX_CARDS} 之间")
    if len(focus) != 1:
        raise ValueError("指定颜色需为单个字符")
    if not 1 <= players <= n:
        raise ValueError("手数需在 1 到牌数之间")
    if not 0 <= rounds <= MAX_ROUNDS or not 0 <= tolerance <= 1:
        raise ValueError(f"最大轮数需为 0..{MAX_ROUNDS}，容忍度需为 0..1")
    if not rules or any(rule not in ("block", "round") for rule in rules):
        raise ValueError("发牌规则需为 block 或 round")
    labeled, examples, layers = histogram(deck, focus, players, rules)
    total = factorial(n)
    report = {"deck": deck, "focus": focus, "players": players, "seats_0based": {
        rule: seats(n, players, rule) for rule in rules}, "tolerance": str(tolerance),
        "uniform_denominator": total, "label_class_examples_0based": examples, "rounds": []}
    for k in range(rounds + 1):
        a = 2**k
        weights = [comb(a+n-1-d, n) for d in range(n)]
        denominator = a**n
        entries = [(f"inverse_descents={d}", labeled[d], weights[d], 1) for d in sorted(labeled)]
        result = {"labeled": evaluate(entries, total, denominator)}
        for layer, counts in layers.items():
            entries = ((key, 1, sum(weights[d]*v for d, v in h.items()), sum(h.values()))
                       for key, h in sorted(counts.items()))
            result[layer] = evaluate(entries, total, denominator)
        report["rounds"].append({"k": k, "shuffle_denominator": denominator, "layers": result})
    summarize_thresholds(report, tolerance)
    return report


def summarize_thresholds(report, tolerance):
    rounds = report["rounds"]
    labeled_bound_at = next((row["k"] for row in rounds
                             if Fraction(row["layers"]["labeled"]["tv"]) <= tolerance), None)
    crossing, rebound, since, certificates, increases = {}, {}, {}, {}, {}
    for layer in rounds[0]["layers"]:
        values = [Fraction(row["layers"][layer]["tv"]) for row in rounds]
        inside = [tv <= tolerance for tv in values]
        first = next((k for k, passed in enumerate(inside) if passed), None)
        crossing[layer] = first
        rebound[layer] = next((k for k, passed in enumerate(inside)
                               if first is not None and k > first and not passed), None)
        last_above = max((k for k, passed in enumerate(inside) if not passed), default=-1)
        since[layer] = last_above + 1 if inside[-1] else None
        increases[layer] = [
            {"from_k": k, "to_k": k+1, "lower_inclusive": str(lo), "upper_exclusive": str(hi)}
            for k, (lo, hi) in enumerate(zip(values, values[1:])) if lo < hi
        ]
        # These rows cover the full uniform support, including zero shuffle masses.
        outcomes = sum(r["multiplicity"] for r in rounds[0]["layers"][layer]["masses"])
        if outcomes == 1:
            certificates[layer] = {"method":"single_outcome", "verified_at":0,
                                   "upper_bound":"0", "permanent_from":0}
        elif labeled_bound_at is not None:
            full_tv = rounds[labeled_bound_at]["layers"]["labeled"]["tv"]
            certificates[layer] = {"method":"labeled_contraction", "verified_at":labeled_bound_at,
                                   "upper_bound":full_tv, "permanent_from":since[layer]}
        else:
            certificates[layer] = None
    report.update(first_at_or_below=crossing, first_above_after_crossing=rebound, in_range_since=since,
                  tail_certificates=certificates, rebound_intervals=increases)


def display(report):
    print(f"初始牌序 {report['deck']}    每手统计 {report['focus']}    总变差容忍度 {report['tolerance']}")
    for rule, recipients in report["seats_0based"].items():
        print(f"{rule}: 发牌座位（从0计） {','.join(map(str,recipients))}")
    keys = list(report["first_at_or_below"])
    print("轮数\t" + "\t".join(keys))
    for row in report["rounds"]:
        print(str(row["k"])+"\t"+"\t".join(row["layers"][key]["tv"] for key in keys))
    print("首次达标\t" + "\t".join("范围内未到" if x is None else str(x)
                              for x in report["first_at_or_below"].values()))
    print("首次重新超标\t" + "\t".join("窗口内未见" if x is None else str(x)
                              for x in report["first_above_after_crossing"].values()))
    print("截至末轮持续达标的起点\t" + "\t".join("末轮超标" if x is None else str(x)
                              for x in report["in_range_since"].values()))
    print("经证实永久达标的起点\t" + "\t".join(
        "尚未认证" if cert is None else str(cert["permanent_from"])
        for cert in report["tail_certificates"].values()))
    for key, cert in report["tail_certificates"].items():
        if cert is not None:
            reason = "惟一可能结果" if cert["method"] == "single_outcome" else "标号总变差收缩"
            print(f"  {key}  {reason}，第 {cert['verified_at']} 轮起的上界 {cert['upper_bound']}")
    for key, increases in report["rebound_intervals"].items():
        for change in increases:
            print(f"  {key}  第 {change['from_k']}→{change['to_k']} 轮，由达标变为超标的阈值区间 "
                  f"[{change['lower_inclusive']}, {change['upper_exclusive']})")
    print("末轮最大单结果绝对偏差（保留符号）")
    for key, layer in report["rounds"][-1]["layers"].items():
        worst = layer["worst"]
        print(f"  {key}  {worst['outcome']}  {worst['shuffle_minus_uniform']}")


def main():
    parser = argparse.ArgumentParser(description="比较正向 GSR 洗牌后标号、牌色串和每手指定颜色张数的精确偏差")
    parser.add_argument("--deck", default="RRRBBB", help="从牌顶到牌底，每个字符代表一张牌的颜色")
    parser.add_argument("--focus", default="R", help="每手要统计的颜色字符")
    parser.add_argument("--hands", type=int, default=2, help="手数，额外牌按座位从0起分配")
    parser.add_argument("--deal", choices=["block","round","both"], default="both")
    parser.add_argument("--rounds", type=int, default=5, help="从0计算至此轮，含端点")
    parser.add_argument("--tolerance", default="1/10", help="总变差阈值，可用分数或小数")
    parser.add_argument("--json", type=Path, help="导出包含所有投影质量和标号等概率类的精确数据")
    args = parser.parse_args()
    try:
        tol = Fraction(args.tolerance)
        report = experiment(args.deck, args.focus, args.hands,
                            ("block","round") if args.deal == "both" else (args.deal,), args.rounds, tol)
    except (ValueError, ZeroDivisionError) as e:
        parser.error(str(e))
    display(report)
    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
