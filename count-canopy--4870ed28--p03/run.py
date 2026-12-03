"""Compare richness of two finite count tables without replacement."""
import argparse
import csv
from decimal import Decimal, localcontext, MAX_EMAX, MIN_EMIN
from pathlib import Path
import sys

from canopy import classify, curve, expectation, intervals, rank_chances, richness

ROOT = Path(__file__).resolve().parent
COMPARE_HEADER = ("group_a", "group_b", "total_a", "total_b", "raw_a", "raw_b",
                  "depth", "expected_a", "expected_b", "delta_a_b", "relation", "sign_a_b")


def read_counts(path):
    groups = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, []) != ["group", "category", "count"]:
            raise ValueError("首行须为 group,category,count")
        for fields in reader:
            if len(fields) != 3:
                raise ValueError(f"第 {reader.line_num} 行需要三个字段")
            group, category, value = (s.strip() for s in fields)
            if not group or not category or not value.isascii() or not value.isdecimal():
                raise ValueError(f"第 {reader.line_num} 行名称为空或计数不是非负整数")
            counts = groups.setdefault(group, {})
            if category in counts:
                raise ValueError(f"第 {reader.line_num} 行重复记录了 {group}/{category}")
            counts[category] = int(value)
    if len(groups) != 2:
        raise ValueError("输入文件须恰好有两组数据")
    return {group: tuple(counts.values()) for group, counts in groups.items()}


def number(value):
    """Preserve nonzero magnitudes, including differences below binary64 range."""
    with localcontext() as ctx:
        ctx.prec = 22
        ctx.Emax, ctx.Emin = MAX_EMAX, MIN_EMIN
        x = Decimal(value.numerator) / Decimal(value.denominator)
        return format(x, ".9e" if x and abs(x) < Decimal("1e-8") else ".9f")


def rational(value):
    return f"{Decimal(value.numerator):f}/{Decimal(value.denominator):f}"


def comparison(name_a, name_b, a, b, depth, ea, eb, fraction):
    ra, rb = richness(a), richness(b)
    delta = ea - eb
    row = (name_a, name_b, sum(a), sum(b), ra, rb, depth,
           number(ea), number(eb), number(delta), classify(ra-rb, delta),
           (delta > 0) - (delta < 0))
    return (*row, rational(delta)) if fraction else row


def main():
    parser = argparse.ArgumentParser(description="共同抽样深度下两个有限计数表的类别数排序")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="运行预置逆转与恢复案例")
    compare = commands.add_parser("compare", help="按指定深度输出比较 CSV")
    compare.add_argument("input", type=Path)
    compare.add_argument("--depth", nargs="+", type=int, required=True)
    curve_cmd = commands.add_parser("curve", help="逐深度输出曲线、小量级和精确符号")
    curve_cmd.add_argument("input", type=Path)
    chance = commands.add_parser("chance", help="计算两组各抽一次的严格三态概率")
    chance.add_argument("input", type=Path)
    chance.add_argument("--depth", nargs="+", type=int, required=True)
    for command in (compare, curve_cmd, chance):
        command.add_argument("--fraction", action="store_true", help="附加约分后的精确分数")
    scan = commands.add_parser("scan", help="扫描全部合法整数深度，合并同号区间")
    scan.add_argument("input", type=Path)
    experiment = commands.add_parser("experiment", help="重算预注册实验及原始抽样")
    experiment.add_argument("--output", type=Path, required=True, help="填写新的输出目录")
    args = parser.parse_args()
    try:
        if args.command == "experiment":
            from experiment import reproduce
            reproduce(args.output)
            print(args.output)
            return
        path = ROOT / "examples/tail2.csv" if args.command == "demo" else args.input
        groups = read_counts(path)
        (name_a, a), (name_b, b) = groups.items()
        writer = csv.writer(sys.stdout, lineterminator="\n")
        if args.command == "scan":
            writer.writerow(("group_a", "group_b", "first_depth", "last_depth", "sign_a_b", "relation"))
            for row in intervals(a, b):
                writer.writerow((name_a, name_b, *row))
            return
        limit = min(sum(a), sum(b))
        fraction = getattr(args, "fraction", False)
        if args.command == "chance":
            if any(not 0 <= m <= limit for m in args.depth):
                raise ValueError(f"共同深度必须介于 0 和 {limit} 之间")
            header = ("group_a", "group_b", "depth", "p_a_lt_b", "p_equal", "p_a_gt_b")
            writer.writerow((*header, "fraction_lt", "fraction_eq", "fraction_gt") if fraction else header)
            for m in args.depth:
                probs = rank_chances(a, b, m)
                row = (name_a, name_b, m, *(number(p) for p in probs))
                writer.writerow((*row, *(rational(p) for p in probs)) if fraction else row)
            return
        if args.command == "curve":
            rows = zip(range(limit+1), curve(a, limit), curve(b, limit))
        else:
            depths = (36, 240) if args.command == "demo" else args.depth
            if any(not 0 <= m <= limit for m in depths):
                raise ValueError(f"共同深度必须介于 0 和 {limit} 之间")
            rows = ((m, expectation(a, m), expectation(b, m)) for m in depths)
        writer.writerow((*COMPARE_HEADER, "exact_delta_fraction") if fraction else COMPARE_HEADER)
        for depth, ea, eb in rows:
            writer.writerow(comparison(name_a, name_b, a, b, depth, ea, eb, fraction))
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"错误：{error}\n")


if __name__ == "__main__":
    main()
