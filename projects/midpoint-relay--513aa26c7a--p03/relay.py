#!/usr/bin/env python3
"""Command line interface for the midpoint relay experiment."""
import argparse
import csv
from fractions import Fraction
import json
import sys

from geometry import analytic_runs, midpoint_geometry
from locate import locate
from rounding import MODES, read_tick, scan, trace, validate


def precision_args(parser):
    parser.add_argument("--grid-bits", type=int, default=14, help="源格点小数位数 (默认 14)")
    parser.add_argument("--q", type=int, default=4, help="中间有效位数 (默认 4)")
    parser.add_argument("--p", type=int, default=3, help="目标有效位数 (默认 3)")


def cli():
    parser = argparse.ArgumentParser(description="两次舍入之间 · 单位区间精度转换实验")
    pages = parser.add_subparsers(dest="command", required=True)
    single = pages.add_parser("trace", help="检查一个输入的邻数与舍入链")
    precision_args(single)
    single.add_argument("--x", default="73/64", help="二进有理数，例如 73/64 或 0b1.001001")
    single.add_argument("--via", choices=["both", *MODES], default="both")
    single.add_argument("--final", choices=MODES, default="nearest")
    single.add_argument("--json", action="store_true", help="结构化输出")
    local = pages.add_parser("locate", help="按输入或目标格直接查询有符号反例区间")
    precision_args(local)
    local.add_argument("--via", choices=MODES, default="nearest")
    query_kind = local.add_mutually_exclusive_group(required=True)
    query_kind.add_argument("--x", help="所查精确输入")
    query_kind.add_argument("--cell", type=int, help="从 0 起的目标格序号，自动选取见证")
    one = pages.add_parser("scan", help="穷举一对精度，输出 JSON 或分层 CSV")
    precision_args(one)
    one.add_argument("--strata", action="store_true", help="按目标下邻数奇偶与到中点距离分组")
    matrix = pages.add_parser("matrix", help="输出 p=2…8、q=p+1…p+5 的完整 CSV")
    matrix.add_argument("--grid-bits", default=14, type=int)
    matrix_formats = matrix.add_mutually_exclusive_group()
    matrix_formats.add_argument("--baseline", action="store_true", help="在汇总表附加解析预测和差值")
    matrix_formats.add_argument("--runs", action="store_true", help="逐个输出非零偏差区间，可无损还原全部反例")
    matrix_formats.add_argument("--analytic-runs", action="store_true", help="用解析端点输出分歧区间")
    for sub in (one, matrix):
        sub.add_argument("--check", action="store_true", help="对每次转换使用独立邻值表比对")
    args = parser.parse_args()
    try:
        if args.command == "trace":
            validate(args.grid_bits, args.q, args.p, 256)
            tick = read_tick(args.x, 1 << args.grid_bits)
            data = trace(tick, args.grid_bits, args.q, args.p,
                         MODES if args.via == "both" else (args.via,), args.final)
            if args.json:
                print(json.dumps(data, ensure_ascii=False, indent=2))
            else:
                print(f"x = {data['x']} ({data['binary']}₂), tick = {tick}")
                print("直接转换")
                print_step(data["direct"])
                for name, chain in data["chains"].items():
                    print(f"经过 {name} 再 {args.final}，相对直接转换 {chain['signed_ulp']:+d} ULP")
                    print_step(chain["first"])
                    print_step(chain["second"])
        elif args.command == "locate":
            validate(args.grid_bits, args.q, args.p, 256)
            data = locate(args.grid_bits, args.q, args.p, args.via, args.x, args.cell)
            print(json.dumps(data, indent=2))
        elif args.command == "scan":
            validate(args.grid_bits, args.q, args.p)
            stats, strata, _ = scan(args.grid_bits, args.q, args.p, args.check, args.strata)
            if args.strata:
                writer = csv.writer(sys.stdout, lineterminator="\n")
                writer.writerow(["lower_parity", "signed_midpoint_ticks", "eligible",
                                 "nearest_fails", "odd_fails", "nearest_rate", "odd_rate"])
                for (parity, offset), (total, ne, odd) in sorted(strata.items()):
                    writer.writerow([parity, offset, total, ne, odd,
                                     Fraction(ne, total), Fraction(odd, total)])
            else:
                print(json.dumps({"grid_bits": args.grid_bits, "q": args.q, "p": args.p,
                                  "inputs": 1 << args.grid_bits, "oracle_checked": args.check,
                                  "geometry": midpoint_geometry(args.grid_bits, args.q, args.p),
                                  "modes": stats}, indent=2))
        else:
            validate(args.grid_bits, 13, 8)
            matrix_output(args)
    except (ValueError, ZeroDivisionError) as error:
        parser.error(str(error))


def print_step(step):
    a, b, r = (step[k] for k in ("lower", "upper", "result"))
    mid = "已精确表示" if step["exact"] else f"中点 {step['midpoint']}"
    print(f"  {step['input']} → {step['precision']} 位 {step['mode']}   "
          f"[{a['value']} ({a['binary']}₂), {b['value']} ({b['binary']}₂)]   "
          f"{mid}   → {r['value']}")


def matrix_output(args):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    fields = ["grid_bits", "p", "q", "mode"]
    if args.runs or args.analytic_runs:
        writer.writerow([*fields, "first_tick", "last_tick", "signed_ulp"])
    else:
        writer.writerow([*fields, "eligible", "count", "rate", "least_tick", "least",
                         "shortest_tick", "shortest", "max_abs_ulp",
                         *(["predicted_count", "count_minus_predicted"] if args.baseline else [])])
    for p in range(2, 9):
        for q in range(p + 1, p + 6):
            if args.analytic_runs:
                for mode in MODES:
                    for start, last, delta in analytic_runs(args.grid_bits, q, p, mode):
                        writer.writerow([args.grid_bits, p, q, mode, start, last, delta])
                if not args.check:
                    continue
                # --check also verifies the two enumeration models and every endpoint.
                _, _, measured = scan(args.grid_bits, q, p, check=True, with_runs=True)
                predicted = [(mode, *row) for mode in MODES
                             for row in analytic_runs(args.grid_bits, q, p, mode)]
                if sorted(measured) != predicted:
                    raise ArithmeticError(f"区间不一致 p={p}, q={q}")
                continue
            stats, _, runs = scan(args.grid_bits, q, p, args.check, with_runs=args.runs)
            if args.runs:
                for mode, start, last, delta in sorted(runs):
                    writer.writerow([args.grid_bits, p, q, mode, start, last, delta])
            else:
                for mode in MODES:
                    row = stats[mode]
                    writer.writerow([args.grid_bits, p, q, mode, 1 << args.grid_bits,
                                     row["count"], row["rate"], row["least_tick"], row["least"],
                                     row["shortest_tick"], row["shortest"], row["max_abs_ulp"],
                                     *([row["predicted_count"], row["count_minus_predicted"]]
                                       if args.baseline else [])])


if __name__ == "__main__":
    cli()
