"""CLI for the reproducible aliasing experiment. Run python alias_lab.py --help."""
import argparse
import csv
import json
from collections import defaultdict
from dataclasses import asdict
from math import fsum
from pathlib import Path
from random import Random

from quadrature import Signal, blind_signal, cases, compare


def inspect(args):
    signal = Signal.from_record(json.loads(args.signal.read_text(encoding="utf-8")))
    results = compare(signal, args.n, Random(args.seed), args.tolerance,
                      args.error_limit, args.shifts)
    if args.json:
        print(json.dumps({"truth": signal.constant, "n": args.n, "seed": args.seed,
                          "tolerance": args.tolerance, "error_limit": args.error_limit,
                          "results": [asdict(r) for r in results]}, ensure_ascii=False, indent=2))
        return
    print(f"真积分 {signal.constant:g}  ·  每法 {2 * args.n} 次求值  ·  随机种子 {args.seed}")
    print(f"判定条件  差值/极差 ≤ {args.tolerance:g} 接受，绝对误差 > {args.error_limit:g} 算错")
    for r in results:
        label = ("假收敛" if r.wrong else "接受，准确") if r.accepted else (
            "报警，结果超差" if r.wrong else "报警，结果准确")
        print(f"\n{r.method:7}  {label}   积分 {r.estimate:.9g}   "
              f"诊断量 {r.diagnostic:.6g}   绝对误差 {r.error:.6g}")
        print("  网格 (点数, 格内偏移) → 节点均值")
        for m, s, y in zip(r.nodes, r.shifts, r.means):
            print(f"  ({m}, {s:.9g}) → {y:.9g}")
        print(f"  实际求值 {r.calls} 次，解析复核最大差 {r.oracle_delta:.3g}")


def study(args):
    groups = defaultdict(list)
    rows = []
    for family, idx, signal, shift_seed in cases():
        results = compare(signal, 32, Random(shift_seed))
        for r in results:
            groups[family, r.method].append(r)
            row = {"family": family, "case": idx, "truth": signal.constant,
                   "terms": json.dumps(signal.terms), "shift_seed": shift_seed, **asdict(r)}
            for field in ("shifts", "nodes", "means"):
                row[field] = json.dumps(row[field])
            rows.append(row)
    if args.csv:
        with args.csv.open("w", encoding="utf-8", newline="") as dest:
            writer = csv.DictWriter(dest, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print("N=32  每种方法 64 次求值  主种子 58411  诊断容差=误差阈值=0.01")
    print("族 / 方法           假收敛/全族   接受数   正确拒绝   准确却拒绝   平均绝对误差    最大绝对误差")
    for (family, method), records in groups.items():
        missed = sum(r.accepted and r.wrong for r in records)
        accepted = sum(r.accepted for r in records)
        alarm = sum(not r.accepted and r.wrong for r in records)
        false_alarm = sum(not r.accepted and not r.wrong for r in records)
        errors = [r.error for r in records]
        print(f"{family:8} {method:6}      {missed:2}/{len(records)}       {accepted:2}       "
              f"{alarm:2}        {false_alarm:2}        {fsum(errors)/len(errors):.6g}       {max(errors):.6g}")
    print("\n配对假收敛差（随机减嵌套，百分点）  改善例 / 变差例")
    for family in ("low", "resonant", "mixed"):
        up = down = 0
        for a, b in zip(groups[family, "nested"], groups[family, "random"]):
            ma, mb = a.accepted and a.wrong, b.accepted and b.wrong
            up += ma and not mb
            down += mb and not ma
        size = len(groups[family, "nested"])
        print(f"{family:8} {(down-up)*100/size:+8.3f} pp    {up:2} / {down:2}")
    worst = max(row["oracle_delta"] for row in rows)
    print(f"全部 {len(rows)} 条方法记录的最大解析复核差 {worst:.3g}")


def main():
    parser = argparse.ArgumentParser(description="错格积分 · 等预算周期梯形实验")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("inspect", help="改变信号、N、偏移，检查单个反例")
    run.add_argument("signal", type=Path, help="UTF-8 JSON 信号文件")
    run.add_argument("--n", type=int, default=32, help="嵌套法粗网格的点数")
    run.add_argument("--seed", type=int, default=58411, help="四次随机平移的种子")
    run.add_argument("--shifts", nargs=4, type=float, metavar="S", help="额外验证四个格内偏移")
    run.add_argument("--tolerance", type=float, default=0.01, help="接受诊断量的上限")
    run.add_argument("--error-limit", type=float, default=0.01, help="绝对误差判定阈值")
    run.add_argument("--json", action="store_true", help="输出完整数值 JSON")
    run.set_defaults(func=inspect)
    blind = commands.add_parser("blind", help="针对给定四个平移，构造对全部平移漏报的单位积分信号")
    blind.add_argument("--n", type=int, default=32)
    blind.add_argument("--shifts", nargs=4, type=float, required=True)
    blind.set_defaults(func=lambda a: print(json.dumps(blind_signal(a.n, a.shifts), indent=2)))
    exp = commands.add_parser("study", help="复现预登记的 192 个同预算配对试验")
    exp.add_argument("--csv", type=Path, help="逐信号、逐方法导出完整记录")
    exp.set_defaults(func=study)
    args = parser.parse_args()
    try:
        args.func(args)
    except (OSError, ValueError, OverflowError) as error:
        parser.exit(2, f"输入或输出错误：{error}\n")


if __name__ == "__main__":
    main()
