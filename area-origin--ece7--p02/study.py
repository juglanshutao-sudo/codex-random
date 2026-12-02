"""Reproduce the registered experiment or examine a single exact-coordinate ring."""
import argparse
import csv
import json
import sys
from fractions import Fraction
from pathlib import Path

from area import measure

M = 2**28
SHAPES = {
    "unit": [(0, 0), (1, 0), (1, 1), (0, 1)],
    "elbow": [(0, 0), (7, 0), (7, 2), (2, 2), (2, 5), (0, 5)],
    "needle": [(0, 0), (M, M - 1), (M + 1, M)],
    "strip": [(0, 0), (M, 0), (M, M), (0, M), (0, 16)]
            + [(-1, y) for y in range(16, -1, -1)],
}
OFFSETS = [0] + [2**k for k in (12, 24, 27, 30, 40, 48, 52, 53, 54, 60)]


def suite_rows():
    for name, vertices in SHAPES.items():
        for offset in OFFSETS:
            for direction, ring in (("ccw", vertices), ("cw", vertices[::-1])):
                for row in measure(ring, offset):
                    yield {"shape": name, "offset_m": offset, "direction": direction, **row}


def starting_points(vertices, offset):
    """Keep winding and edges fixed while moving the first vertex."""
    for first in range(len(vertices)):
        ring = vertices[first:] + vertices[:first]
        for row in measure(ring, offset):
            yield {"first_vertex": first, **row}


def parse_ring(source):
    points = json.loads(source, parse_float=Fraction)
    if not isinstance(points, list) or len(points) < 3:
        raise ValueError("JSON 需要至少三项 [x, y] 顶点")
    result = []
    for index, vertex in enumerate(points):
        if not isinstance(vertex, list) or len(vertex) != 2:
            raise ValueError(f"顶点 {index} 需要两个坐标")
        if any(type(value) not in (str, int, Fraction) for value in vertex):
            raise ValueError(f"顶点 {index} 坐标须为有限整数、小数或有理数字符串")
        try:
            result.append(tuple(Fraction(value) for value in vertex))
        except (ValueError, ZeroDivisionError) as error:
            raise ValueError(f"顶点 {index} 含无效有理数") from error
    return result


def csv_rows(rows, stream):
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def report(rows):
    lines = [
        "# 大坐标下的面积误差",
        "",
        "每个方法在相同的 88 个输入上各运行一次。误差均以精确分数比较，面积单位为平方米。",
        "",
        "| 方法 | 有算术误差的输入 | 有输入面积变化的输入 | 最大绝对算术误差（平方米） |",
        "|---|---:|---:|---:|",
    ]
    for method in ("world_plain", "world_fsum", "local_plain", "local_fsum"):
        sample = [r for r in rows if r["method"] == method]
        count = sum(r["arithmetic_delta_m2"] != 0 for r in sample)
        changed = sum(r["input_delta_m2"] != 0 for r in sample)
        worst = max(abs(r["arithmetic_delta_m2"]) for r in sample)
        lines.append(f"| {method} | {count} | {changed} | {worst} |")
    lines.extend([
        "",
        "## 事前预测与逐项核对",
        "",
        "下表均使用逆时针顺序。每行数值顺次为理想面积、已表示面积、实际输出（平方米）。",
        "",
        "| 预测 | 形状及偏移（米） | 方法 | 预期 | 实测 | 结论 |",
        "|---|---|---|---|---|---|",
    ])
    phases = ["input_delta_m2", "origin_delta_m2", "determinant_delta_m2",
              "summation_delta_m2", "halving_delta_m2"]
    keys = {(r["shape"], r["offset_m"], r["direction"], r["method"]): r for r in rows}
    expected = [
        (1, "unit", 2**30, 1, 1, (0, 0, 1, 1)),
        (2, "unit", 2**53, 1, 0, (0, 0, 0, 0)),
        (3, "needle", 0, Fraction(1, 2), Fraction(1, 2), (None, None, None, 0)),
        (4, "strip", 0, M*M + 16, M*M + 16, (M*M, M*M + 16, None, None)),
    ]
    for number, shape, offset, ideal, represented, answers in expected:
        for method, wanted in zip(("world_plain", "world_fsum", "local_plain", "local_fsum"), answers):
            if wanted is None:
                continue
            row = keys[shape, offset, "ccw", method]
            actual = tuple(row[k] for k in ("ideal_m2", "represented_m2", "returned_m2"))
            target = (ideal, represented, Fraction(wanted))
            verdict = "符合" if actual == target else "偏离"
            if number == 2 and row["distinct_read"] != 1:
                verdict = "偏离"
            def display(values):
                return " / ".join(map(str, values))
            lines.append(f"| {number} | {shape}，{offset} | {method} | {display(target)} "
                         f"| {display(actual)} | {verdict} |")
    lines.extend(["", "方向、偏移和方法的完整记录见同目录 rows.csv；条件与单位见 PROTOCOL.md。", ""])
    lines.extend(["## 精确误差账", "", "下表记录各阶段产生非零有符号误差的行数。单行可跨多列。每行各项之和均等于面积总误差。", "",
                  "|方法|输入|局部化|边行列式|求和|除二|", "|---|---:|---:|---:|---:|---:|"])
    for method in ("world_plain", "world_fsum", "local_plain", "local_fsum"):
        group = [r for r in rows if r["method"] == method]
        counts = [sum(r[column] != 0 for r in group) for column in phases]
        lines.append("|" + "|".join([method, *map(str, counts)]) + "|")
    return "\n".join([*lines, ""])


def main():
    parser = argparse.ArgumentParser(description="从精确有理坐标诊断平面带符号面积误差")
    commands = parser.add_subparsers(dest="command", required=True)
    suite = commands.add_parser("run", help="运行预注册的全部实验")
    suite.add_argument("--out", type=Path, required=True, help="输出 rows.csv 和 report.md 的目录")
    for name, description in (
        ("inspect", "诊断单个自定义坐标环，CSV 写入标准输出"),
        ("rotate", "保持边与方向不变，检查每个起始顶点和累加起点"),
    ):
        command = commands.add_parser(name, help=description)
        command.add_argument("ring", type=Path, help="JSON 顶点数组")
        command.add_argument("--offset", default="0", help="两个轴同时增加的有理数米数，默认 0")
    args = parser.parse_args()
    if (sys.float_info.radix, sys.float_info.mant_dig, sys.float_info.max_exp) != (2, 53, 1024):
        parser.exit(2, "错误：实验要求 binary64 浮点数\n")
    try:
        if args.command == "run":
            rows = list(suite_rows())
            args.out.mkdir(parents=True, exist_ok=True)
            with (args.out / "rows.csv").open("w", newline="", encoding="utf-8") as stream:
                csv_rows(rows, stream)
            (args.out / "report.md").write_text(report(rows), encoding="utf-8")
            print(f"{len(rows)} 行，保存至 {args.out}")
        else:
            vertices = parse_ring(args.ring.read_text(encoding="utf-8"))
            offset = Fraction(args.offset)
            analyze = starting_points if args.command == "rotate" else measure
            rows = [{"offset_m": offset, **r} for r in analyze(vertices, offset)]
            csv_rows(rows, sys.stdout)
    except (OSError, ValueError, ZeroDivisionError, OverflowError) as error:
        parser.exit(2, f"错误：{error}\n")


if __name__ == "__main__":
    main()
