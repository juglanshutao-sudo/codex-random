"""Exact single forward riffle, three fixed hands. Python standard library."""
import argparse
import csv
from collections import Counter
from fractions import Fraction
from itertools import product
from math import comb, prod
from pathlib import Path
from tempfile import TemporaryDirectory

DEFAULT = "RRRRRRBBBBBB"
PRIMARY = (Fraction(1, 4), Fraction(1, 2), Fraction(3, 4))
GRID = tuple(Fraction(i, 16) for i in range(17))


def rules_for(deck, custom=None):
    if not 3 <= len(deck) <= 18 or len(deck) % 3 or set(deck) - set("RB"):
        raise ValueError("牌序须为 3 至 18 个 R/B，长度为 3 的倍数。")
    hand_size = len(deck) // 3
    rules = {
        "cyclic": "ABC" * hand_size,
        "snake": ("ABCCBA" * hand_size)[:len(deck)],
        "block": "".join(seat * hand_size for seat in "ABC"),
    }
    if custom is not None:
        if Counter(custom) != Counter(rules["cyclic"]):
            raise ValueError("自定义模板须与牌序同长，A/B/C 各占三分之一。")
        rules["custom"] = custom
    return rules


def cut_layers(deck, rules):
    """Result[rule][cut][outcome] counts words, never divided by cut size."""
    n = len(deck)
    layers = {name: [Counter() for _ in range(n + 1)] for name in rules}
    seat_lists = {name: [ord(s) - ord("A") for s in template] for name, template in rules.items()}
    for word in range(1 << n):
        k = word.bit_count()
        left, right = 0, k
        reds = []
        for position in range(n):
            if word & (1 << position):
                card = deck[left]
                left += 1
            else:
                card = deck[right]
                right += 1
            if card == "R":
                reds.append(position)
        for name, seats in seat_lists.items():
            hand = [0, 0, 0]
            for position in reds:
                hand[seats[position]] += 1
            layers[name][k][tuple(hand)] += 1
    return layers


def uniform(deck):
    size = len(deck) // 3
    red = deck.count("R")
    return {
        x: Fraction(prod(comb(size, i) for i in x), comb(len(deck), red))
        for x in product(range(size + 1), repeat=3) if sum(x) == red
    }


def law(layers, q):
    n = len(layers) - 1
    a, b = q.numerator, q.denominator
    counts = Counter()
    for k, layer in enumerate(layers):
        weight = a**k * (b - a)**(n - k)
        for outcome, ways in layer.items():
            counts[outcome] += weight * ways
    return {outcome: Fraction(v, b**n) for outcome, v in counts.items() if v}


def tv(left, right):
    return sum((abs(left.get(k, 0) - right.get(k, 0)) for k in left.keys() | right.keys()), Fraction()) / 2


def marginal(law_, seat):
    projected = Counter()
    for x, mass in law_.items():
        projected[x[seat]] += mass
    return projected


def table(dest, header, rows):
    with dest.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def experiment(dest, deck, qs, custom, reverse):
    rules = rules_for(deck, custom)
    decks = {"input": deck}
    if reverse:
        decks["reversed"] = deck[::-1]
    raw, joint, scores, margins, diffs, worst = [], [], [], [], [], []
    fair = uniform(deck)
    fair_margins = [marginal(fair, i) for i in range(3)]
    for start, order in decks.items():
        kernels = cut_layers(order, rules)
        for name, layers in kernels.items():
            for k, layer in enumerate(layers):
                raw.extend((start, name, k, *x, count) for x, count in sorted(layer.items()))
        by_rule = {name: {} for name in rules}
        for q in qs:
            values = {}
            for name, layers in kernels.items():
                actual = law(layers, q)
                for x, base in fair.items():
                    joint.append((start, q, name, *x, actual.get(x, 0), base))
                values[name] = by_rule[name][q] = tv(actual, fair)
                for seat in range(3):
                    distance = tv(marginal(actual, seat), fair_margins[seat])
                    margins.append((start, q, name, "ABC"[seat], distance))
            for name, value in values.items():
                rank = 1 + sum(other < value for other in values.values())
                scores.append((start, q, name, value, rank))
            diffs.append((start, q, values["snake"] - values["cyclic"]))
        for name, curve in by_rule.items():
            max_tv = max(curve.values())
            worst.extend((start, name, q, max_tv) for q, val in curve.items() if val == max_tv)

    table(dest / "cut_counts.csv", ["start","rule","k","A","B","C","word_count"], raw)
    table(dest / "joint.csv", ["start","q","rule","A","B","C","probability","fair"], joint)
    table(dest / "rank.csv", ["start","q","rule","joint_tv","rank"], scores)
    table(dest / "seat_tv.csv", ["start","q","rule","seat","marginal_tv"], margins)
    table(dest / "differences.csv", ["start","q","snake_minus_cyclic"], diffs)
    table(dest / "worst.csv", ["start","rule","q","joint_tv"], worst)
    lines = ["# 三家红牌数实验报告", "", f"输入牌序 `{deck}`。每家 {len(deck)//3} 张，只洗一次。",
             f"参数网格为 {', '.join(map(str, qs))}。", ""]
    for name, template in rules.items():
        lines.append(f"- {name} 使用 `{template}`。")
    lines += ["", "## 往返与循环的联合 TV 差", "", "差值小于零时，往返更接近公平。", "",
              "|起始牌序|q|往返减循环（精确值）|小数|","|---|---:|---:|---:|"]
    for start, q, value in diffs:
        lines.append(f"|{start}|{q}|{value}|{float(value):+.6f}|")
    main = {q: v for start, q, v in diffs if start == "input" and q in PRIMARY}
    if deck == DEFAULT and set(main) == set(PRIMARY):
        result = "在声明范围内获得支持" if all(v < 0 for v in main.values()) else "假设被反驳"
        lines += ["", f"**预注册结论：{result}。**"]
    lines += ["", "rank.csv 给出联合 TV 及并列名次，seat_tv.csv 给出各席边际 TV。",
              "worst.csv 列出每种模板在本次输入网格的所有最坏 q。原始计数和公平联合分布分别见 cut_counts.csv、joint.csv。"]
    (dest / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deck", default=DEFAULT, help="从牌顶起的颜色 R/B")
    parser.add_argument("--template", help="额外比较的完整 A/B/C 座次串")
    parser.add_argument("--q", nargs="+", help="切点二项参数，分数或小数；默认 0 至 1 的十六等分网格")
    parser.add_argument("--reverse", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--out", type=Path, required=True, help="新建的输出目录")
    args = parser.parse_args()
    try:
        rules_for(args.deck, args.template)
        qs = sorted(set(map(Fraction, args.q))) if args.q else GRID
        if any(q < 0 or q > 1 for q in qs):
            raise ValueError("q 须在 [0,1] 内。")
        if args.out.exists():
            raise ValueError("输出路径已存在，请指定新目录。")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent) as temp:
            stage = Path(temp) / "result"
            stage.mkdir()
            experiment(stage, args.deck, qs, args.template, args.reverse)
            stage.rename(args.out)
    except (ValueError, ZeroDivisionError, OSError) as exc:
        parser.error(str(exc))
    print(args.out / "report.md")


if __name__ == "__main__":
    main()
