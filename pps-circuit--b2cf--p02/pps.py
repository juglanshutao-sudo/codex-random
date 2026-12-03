"""Inspect systematic probability-proportional-to-size designs on a small frame."""
import argparse
from bisect import bisect_right
from collections import defaultdict, deque
import csv
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import accumulate, combinations, permutations
import json
from pathlib import Path


@dataclass(frozen=True)
class Unit:
    id: str
    size: int
    value: F


def read_frame(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        data = csv.DictReader(stream)
        if data.fieldnames != ["id", "size", "value"]:
            raise ValueError("CSV 表头应为 id,size,value")
        rows = []
        for i, row in enumerate(data, 2):
            try:
                if None in row or None in row.values():
                    raise ValueError()
                rows.append(Unit(row["id"].strip(), int(row["size"]), F(row["value"])))
            except (ValueError, ZeroDivisionError) as exc:
                raise ValueError(f"第 {i} 行需给出 ID、整数规模和有限有理观测值") from exc
    return rows


def validate(frame, n):
    if not 1 <= n <= len(frame):
        raise ValueError("样本数应介于 1 和单位总数之间")
    if len({u.id for u in frame if u.id}) != len(frame):
        raise ValueError("ID 应非空且唯一")
    if any(u.size <= 0 for u in frame):
        raise ValueError("规模应为正整数")
    if max(u.size for u in frame) * n > sum(u.size for u in frame):
        raise ValueError("最大规模超过步长，不能保证抽到 n 个不同单位")


def design(frame, n):
    validate(frame, n)
    ends = list(accumulate(u.size for u in frame))
    step = F(ends[-1], n)
    cuts = sorted({F(0), step, *(end % step for end in ends)})
    pi = {u.id: u.size / step for u in frame}
    ht_value = {u.id: u.value / pi[u.id] for u in frame}
    total = sum(u.value for u in frame)
    mass = defaultdict(F)
    cells = []
    for start, stop in zip(cuts, cuts[1:]):
        sample = tuple(sorted(frame[bisect_right(ends, start + k * step)].id for k in range(n)))
        probability = (stop - start) / step
        estimate = sum(ht_value[i] for i in sample)
        cells.append(dict(start=start, stop=stop, sample=sample, probability=probability, ht=estimate))
        mass[sample] += probability
    ids = sorted(pi)
    joint = {i: {j: F(0) for j in ids} for i in ids}
    for sample, probability in mass.items():
        for i in sample:
            for j in sample:
                joint[i][j] += probability
    zero = [(i, j) for i, j in combinations(ids, 2) if joint[i][j] == 0]
    return dict(order=[u.id for u in frame], step=step, total=total, pi=pi, joint=joint,
                zero_pairs=zero, cells=cells,
                mass=[dict(sample=k, probability=p) for k, p in sorted(mass.items())],
                expectation=sum(c["probability"] * c["ht"] for c in cells),
                variance=sum(c["probability"] * (c["ht"] - total)**2 for c in cells))


def named_orders(frame):
    values = sorted(frame, key=lambda u: (u.value, u.id))
    remaining = deque(values)
    alternating = []
    while remaining:
        alternating.append(remaining.popleft())
        if remaining:
            alternating.append(remaining.pop())
    return {"清册": frame, "规模升序": sorted(frame, key=lambda u: (u.size, u.id)),
            "观测升序": values, "高低交错（低值先）": alternating}


def all_orders(frame):
    if len(frame) > 7:
        raise ValueError("全排列限七个单位，可去掉 --all 比较四种顺序")
    for tail in permutations(frame[1:]):
        yield (frame[0], *tail)


def shuffled_design(frame, n):
    """Mix uniform cyclic orders, weighting each start cell by its true mass."""
    mass = defaultdict(F)
    conditional_variance = F(0)
    orders = 0
    for order in all_orders(frame):
        result = design(order, n)
        orders += 1
        conditional_variance += result["variance"]
        for item in result["mass"]:
            mass[item["sample"]] += item["probability"]
    weighted = {u.id: u.value / result["pi"][u.id] for u in frame}
    ids = sorted(weighted)
    joint = {i: {j: F(0) for j in ids} for i in ids}
    samples = []
    mean = F(0)
    variance = F(0)
    for sample, weight in sorted(mass.items()):
        probability = weight / orders
        estimate = sum(weighted[i] for i in sample)
        mean += probability * estimate
        variance += probability * (estimate - result["total"]) ** 2
        samples.append(dict(sample=sample, probability=probability, ht=estimate))
        for i in sample:
            for j in sample:
                joint[i][j] += probability
    return dict(orders=orders, expectation=mean, variance=variance,
                mean_conditional_variance=conditional_variance/orders,
                joint=joint, zero_pairs=[(i,j) for i,j in combinations(ids,2) if joint[i][j]==0],
                mass=samples)


def describe(result):
    return f"{' → '.join(result['order'])}   方差 {result['variance']}   零对 {len(result['zero_pairs'])}"


def parse_start(text):
    try:
        return F(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("起点须为有限有理数，分母须非零") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", default="samples/main.csv")
    parser.add_argument("-n", type=int, default=3, help="样本数")
    parser.add_argument("--all", action="store_true", help="固定首项遍历循环顺序")
    parser.add_argument("--start", type=parse_start, help="检查输入清册的起点，可用分数")
    parser.add_argument("--json", type=Path, help="保存起点、矩阵、样本和比较")
    parser.add_argument("--shuffle", action="store_true", help="每次独立打乱清册后再抽样，计算混合设计的精确联合矩阵")
    args = parser.parse_args()
    try:
        frame = read_frame(args.csv)
        validate(frame, args.n)
        named = {k: design(v, args.n) for k, v in named_orders(frame).items()}
        output = {"named": named}
        for name, result in named.items():
            print(name, describe(result))
        given = named["清册"]
        if args.start is not None:
            if not 0 <= args.start < given["step"]:
                raise ValueError(f"起点必须在 [0,{given['step']})")
            cell = next(c for c in given["cells"] if c["start"] <= args.start < c["stop"])
            print(f"起点 {args.start} ∈ [{cell['start']},{cell['stop']})，样本 {cell['sample']}，HT {cell['ht']}")
        if args.all:
            rows = []
            for order in all_orders(frame):
                report = design(order, args.n)
                rows.append({k: report[k] for k in ("order", "variance", "zero_pairs")})
            by_id = {u.id: u for u in frame}
            output["orders"] = rows
            for name, func in [("最小", min), ("最大", max)]:
                best = func(rows, key=lambda r: r["variance"])
                output[name] = design([by_id[i] for i in best["order"]], args.n)
                print(name, describe(best))
        if args.shuffle:
            mixture = shuffled_design(frame, args.n)
            output["shuffle"] = mixture
            print(f"均匀打乱 {mixture['orders']} 个循环顺序，支持 {len(mixture['mass'])} 种样本，"
                  f"零对 {len(mixture['zero_pairs'])}，混合方差 {mixture['variance']}")
        if args.json:
            args.json.write_text(json.dumps(output, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"输入错误：{exc}\n")


if __name__ == "__main__":
    main()
