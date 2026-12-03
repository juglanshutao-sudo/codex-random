"""Exact deal comparison over every balanced 12-card color order at three q values."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory

from deal_bias import PRIMARY, rules_for, table


def seat_maps(template, qs):
    """Group paths by the two sets of *original* card positions dealt to A/B."""
    n = len(template)
    layers = {}
    for cut in range(n + 1):
        for left_outputs in combinations(range(n), cut):
            left = set(left_outputs)
            source_seats = [template[i] for i in left_outputs]
            source_seats.extend(template[i] for i in range(n) if i not in left)
            masks = tuple(sum(1 << i for i, s in enumerate(source_seats) if s == seat)
                          for seat in "AB")
            layer = layers.setdefault(masks, Counter())
            layer[cut] += 1
    for masks, layer in layers.items():
        weights = tuple(sum(count * q.numerator**k * (q.denominator-q.numerator)**(n-k)
                            for k, count in layer.items()) for q in qs)
        yield masks[0], masks[1], weights


def fair_counts(n):
    """Counts on A×B coordinates; C is determined by the fixed red total."""
    h, red = n // 3, n // 2
    return [comb(h,a)*comb(h,b)*comb(h,red-a-b) if 0 <= red-a-b <= h else 0
            for a in range(h+1) for b in range(h+1)]


def distances(mask, maps, qs, n, fair):
    stride = n // 3 + 1
    counts = [[0]*len(fair) for _ in qs]
    for a, b, weights in maps:
        outcome = (mask & a).bit_count()*stride + (mask & b).bit_count()
        for row, weight in zip(counts, weights):
            row[outcome] += weight
    fair_den = comb(n,n//2)
    result = []
    for row, q in zip(counts, qs):
        den = q.denominator**n
        if sum(row) != den:
            raise ArithmeticError("incomplete projected law")
        excess = sum(max(0, actual*fair_den - ideal*den) for actual,ideal in zip(row,fair))
        result.append(Fraction(excess, den * fair_den))
    return result


def orders(n=12, qs=PRIMARY):
    rules = rules_for("R"*n)
    maps = {r: tuple(seat_maps(rules[r], qs)) for r in ("snake","cyclic")}
    fair = fair_counts(n)
    for red in combinations(range(n), n//2):
        mask = sum(1 << i for i in red)
        deck = "".join("R" if mask & (1 << i) else "B" for i in range(n))
        snake = distances(mask, maps["snake"], qs, n, fair)
        cyclic = distances(mask, maps["cyclic"], qs, n, fair)
        for q,s,c in zip(qs,snake,cyclic):
            delta = s - c
            winner = "snake" if delta < 0 else "cyclic" if delta > 0 else "tie"
            yield (deck,q,s,c,delta,winner)


def export(dest):
    rows = list(orders())
    table(dest / "orders.csv", ["deck","q","snake_tv","cyclic_tv","snake_minus_cyclic","winner"], rows)
    grouped = Counter((q,winner) for _,q,_,_,_,winner in rows)
    summary = [(q, grouped[q,"snake"], grouped[q,"tie"], grouped[q,"cyclic"]) for q in PRIMARY]
    table(dest / "summary.csv", ["q","snake_closer","equal_tv","cyclic_closer"], summary)
    lines = ["# 全部 924 种六红六黑起始顺序", "",
             "每一种牌序恰好计一次。比较一次洗牌后两模板的三席联合红数 TV。", "",
             "|q|往返较优|平局|循环较优|", "|---:|---:|---:|---:|"]
    lines += [f"|{q}|{s}|{t}|{c}|" for q,s,t,c in summary]
    lines += ["", "同一 q 下三列之和为 924。每个起点的精确结果见 [orders.csv](orders.csv)。",
              "表中数量描述这个有限枚举集；推断真人场景的平均优势还需要实际起手顺序的分布。"]
    (dest / "report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new directory")
    dest = parser.parse_args().out
    try:
        if dest.exists():
            raise ValueError("输出路径已存在，请指定新目录。")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=dest.parent) as temp:
            stage = Path(temp) / "results"
            stage.mkdir()
            export(stage)
            stage.rename(dest)
    except (ValueError,OSError) as error:
        parser.error(str(error))
    print(dest / "report.md")


if __name__ == "__main__":
    main()
