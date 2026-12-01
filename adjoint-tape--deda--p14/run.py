"""Inspect an adjoint tape from the terminal."""
import argparse
import json
import sys
from pathlib import Path

from tape import ProgramError, mapping, run


def read_json(source, label):
    def unique(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise ProgramError(f"{label} 存在重复字段 {name!r}")
            result[name] = value
        return result

    return json.loads(source, object_pairs_hook=unique)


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

    audit = report.get("jacobian")
    if audit is not None:
        print(f"逐坐标 Jacobian {audit['shape']}，列顺序")
        print("  " + "  ".join(f"{c['input']}{c['index']}" for c in audit['columns']))
        for index, reverse, centered in zip(audit['rows'], audit['reverse'], audit['centered']):
            print(f"  {report['output']}{index}  反向 {reverse}  中心差分 {centered}")
        print(f"最大绝对误差 {audit['max_error']:.3g}，超差行列 {audit['failed']}")


def main():
    parser = argparse.ArgumentParser(description="逐边重放张量程序，检查共享和广播的伴随")
    parser.add_argument("graph", type=Path, help="有序 JSON 计算图")
    parser.add_argument("--seed", help="覆盖输出余切量，以 JSON 给出")
    parser.add_argument("--direction", help="覆盖检查方向，以 JSON 对象给出")
    parser.add_argument("--step", type=float, default=1e-5, help="中心差分步长")
    parser.add_argument("--jacobian", action="store_true", help="逐坐标核对小图的完整 Jacobian")
    parser.add_argument("--json", action="store_true", help="导出机器可读的完整回放")
    args = parser.parse_args()
    try:
        data = mapping(read_json(args.graph.read_text(encoding="utf-8"), "图"), "图")
        for key in ("seed", "direction"):
            if getattr(args, key) is not None:
                data[key] = read_json(getattr(args, key), key)
        report = run(data, args.step, args.jacobian)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
        else:
            display(report)
        return int(any(not report[k]["passed"] for k in ("check", "jacobian") if report.get(k)))
    except (OSError, UnicodeError, ProgramError, ValueError) as exc:
        print(f"程序错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
