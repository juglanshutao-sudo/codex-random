"""Command line entry point for Loop Head."""
import argparse
import json
import os
import sys
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

from hydraulics import solve


def read(path):
    def unique(items):
        fields = {}
        for key, value in items:
            if key in fields:
                raise ValueError(f"重复 JSON 字段 {key}")
            fields[key] = value
        return fields

    def decimal_token(token):
        if len(token) > 1024:
            raise ValueError("十进制数字词元最多 1024 字符")
        try:
            value = Decimal(token)
        except InvalidOperation as exc:
            raise ValueError("十进制指数超出解析范围") from exc
        # Canonicalize zero before exact rational conversion, even for 0e-999999999.
        return Decimal(0) if value.is_zero() else value

    def bad_constant(token):
        raise ValueError(f"JSON 不支持数值 {token}")

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_float=decimal_token, parse_constant=bad_constant)


def save(path, result):
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(payload)
            f.flush()
            f.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def display(result):
    labels = {"solved": "绝对水头已求解", "relative": "无锚，只确定相对水头",
              "infeasible": "无解", "unconverged": "未通过残差门槛，以下为迭代近似值"}
    print(f"闭环水头  |  {len(result['components'])} 个连通分量")
    for i, c in enumerate(result["components"], 1):
        print(f"\n分量 {i}  {labels[c['status']]}  [{', '.join(c['members'])}]")
        if "reason" in c:
            print(f"  {c['reason']}，净取水 {c.get('total_demand_exact_L_s', c['total_demand_L_s'])} L/s")
            continue
        if c["head_basis"] == "relative":
            print(f"  取 {c['reference']} = 0 m 作为相对基准")
        print("  节点     水头(m)     取水 / 源供水(L/s)       守恒误差(L/s)")
        for n in c["nodes"]:
            if n["demand_L_s"] is None:
                detail = f"源供水 {n['reservoir_supply_L_s']:+.8g}       定水头"
            else:
                detail = f"取水 {n['demand_L_s']:+.8g}         {n['mass_error_L_s']:.3g}"
            print(f"  {n['id']:<8} {n['head_m']:>10.8g}     {detail}")
        print("  管段     正向端点      带符号流量(L/s)     压降(m)")
        for e in c["edges"]:
            print(f"  {e['id']:<8} {e['from']} → {e['to']}       {e['flow_L_s']:+.9g}       {e['loss_m']:+.9g}")
        for j, loop in enumerate(c["loops"], 1):
            steps = ' '.join(('+' if x['sign'] == 1 else '-') + x['edge'] for x in loop["steps"])
            print(f"  基本环 {j}  {steps}  ΣΔH = {loop['closure_m']:.3g} m")
        print(f"  最大质量残差 {c['max_mass_error_L_s']:.3g} L/s   最大水头残差 {c['max_energy_error_m']:.3g} m")


def main(argv=None):
    parser = argparse.ArgumentParser(description="闭环水头 · 合成管网稳态平衡与环路审计")
    parser.add_argument("model", type=Path, help="UTF-8 JSON 模型，例如 examples/fork.json")
    parser.add_argument("--json", type=Path, metavar="FILE", help="导出所有分量与未舍入的诊断数据")
    args = parser.parse_args(argv)
    try:
        if args.json and args.model.resolve() == args.json.resolve():
            raise ValueError("结果路径和模型路径相同")
        result = solve(read(args.model))
        if args.json:
            save(args.json, result)
        display(result)
        return 0 if result["absolute_solution"] else 2
    except (OSError, ValueError, RecursionError) as exc:
        print(f"输入或导出错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
