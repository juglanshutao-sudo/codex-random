"""Inspect an adjoint tape from the terminal."""
import argparse
import json
import sys
from pathlib import Path

from tape import ProgramError, mapping, run


def display(report):
    print("正向计算")
    for item in report["forward"]:
        print(f"  {item['node']} {item['shape']} = {item['value']}")
    print(f"反向回放，从 {report['output']} 开始，输出余切量 {report['seed']}")
    for item in report["trace"]:
        print(f"  {item['node']} ({item['op']}) 伴随 {item['bar']}")
        for edge in item["edges"]:
            print(f"    位置 {edge['slot']} → {edge['parent']}：原始 {edge['raw']}，"
                  f"归约轴 {edge['sum_axes']}，累计 {edge['before']} + {edge['delta']} = {edge['after']}")
    print("输入梯度")
    for name, value in report["gradients"].items():
        print(f"  {name} = {value}")
    check = report["check"]
    if check:
        print(f"方向检查 {'通过' if check['passed'] else '失败'}：反向 {check['reverse']:.10g}，"
              f"中心差分 {check['centered']:.10g}，偏差 {check['error']:.3g}，容差 {check['tolerance']:.3g}")


def main():
    parser = argparse.ArgumentParser(description="逐边重放张量程序，检查共享和广播的伴随")
    parser.add_argument("graph", type=Path, help="有序 JSON 计算图")
    parser.add_argument("--seed", help="覆盖输出余切量，以 JSON 给出")
    parser.add_argument("--direction", help="覆盖检查方向，以 JSON 对象给出")
    parser.add_argument("--step", type=float, default=1e-5, help="中心差分步长")
    parser.add_argument("--json", action="store_true", help="导出机器可读的完整回放")
    args = parser.parse_args()
    try:
        data = mapping(json.loads(args.graph.read_text(encoding="utf-8")), "图")
        for key in ("seed", "direction"):
            if getattr(args, key) is not None:
                data[key] = json.loads(getattr(args, key))
        report = run(data, args.step)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
        else:
            display(report)
        return int(report["check"] is not None and not report["check"]["passed"])
    except (OSError, UnicodeError, ProgramError, ValueError) as exc:
        print(f"程序错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
