"""Compare richness of two finite count tables without replacement."""
import argparse
import csv
from pathlib import Path
import sys

from canopy import classify, expectation, intervals, richness

ROOT = Path(__file__).resolve().parent
COMPARE_HEADER = ("group_a", "group_b", "total_a", "total_b", "raw_a", "raw_b",
                  "depth", "expected_a", "expected_b", "delta_a_b", "relation")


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


def comparison(group_a, group_b, a, b, depth):
    ea, eb = expectation(a, depth), expectation(b, depth)
    ra, rb = richness(a), richness(b)
    return (group_a, group_b, sum(a), sum(b), ra, rb, depth,
            f"{float(ea):.9f}", f"{float(eb):.9f}", f"{float(ea-eb):.9f}",
            classify(ra-rb, ea-eb))


def main():
    parser = argparse.ArgumentParser(description="共同抽样深度下两个有限计数表的类别数排序")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="运行预置逆转与恢复案例")
    compare = commands.add_parser("compare", help="按指定深度输出比较 CSV")
    compare.add_argument("input", type=Path)
    compare.add_argument("--depth", nargs="+", type=int, required=True)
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
        depths = (36, 240) if args.command == "demo" else args.depth
        limit = min(sum(a), sum(b))
        if any(not 0 <= m <= limit for m in depths):
            raise ValueError(f"共同深度必须介于 0 和 {limit} 之间")
        writer.writerow(COMPARE_HEADER)
        for depth in depths:
            writer.writerow(comparison(name_a, name_b, a, b, depth))
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"错误：{error}\n")


if __name__ == "__main__":
    main()
