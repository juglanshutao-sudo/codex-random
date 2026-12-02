#!/usr/bin/env python3
"""Reduce one two-chamber gas-displacement run. All volumes in cm³."""
import argparse
import json
import math
import os
from pathlib import Path
import statistics
import sys
import tempfile

from pressure_bounds import pressure_assessment


def fields(obj, required, optional=(), where=""):
    if not isinstance(obj, dict):
        raise ValueError(f"{where} 应为 JSON 对象")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing:
        raise ValueError(f"{where} 缺少字段 {', '.join(sorted(missing))}")
    if extra:
        raise ValueError(f"{where} 未知字段 {', '.join(sorted(extra))}")


def number(value, label, positive=False):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError(f"{label} 必须是有限数值")
    if positive and value <= 0:
        raise ValueError(f"{label} 必须大于零")
    return float(value)


def label(value, key):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} 必须是非空文本")
    return value.strip()


def stats(values):
    avg = statistics.mean(values)
    sd = statistics.stdev(values) if len(values) > 1 else None
    return {"n": len(values), "mean": avg, "sd": sd, "min": min(values),
            "max": max(values), "rsd_percent": 100 * sd / avg if sd is not None else None}


def reduce_run(data):
    fields(data, ("name", "fill_first", "pressure_unit", "standard_cm3", "mass_g", "cycles"),
           ("check_cm3", "reading_error_bound"), "实验")
    bound = data.get("reading_error_bound")
    if "reading_error_bound" in data:
        bound = number(bound, "reading_error_bound")
        if bound < 0:
            raise ValueError("reading_error_bound 必须大于等于零")
    name = label(data["name"], "name")
    unit = label(data["pressure_unit"], "pressure_unit")
    direction = data["fill_first"]
    if direction not in ("reference", "sample"):
        raise ValueError("fill_first 请选择 reference 或 sample")
    standard = number(data["standard_cm3"], "standard_cm3", positive=True)
    mass = number(data["mass_g"], "mass_g", positive=True)
    check = number(data["check_cm3"], "check_cm3", positive=True) if "check_cm3" in data else None
    if not isinstance(data["cycles"], list):
        raise ValueError("cycles 应为数组")

    groups = {kind: [] for kind in ("blank", "standard", "sample", "check")}
    ids = set()
    ledger = []
    for index, row in enumerate(data["cycles"], 1):
        where = f"第 {index} 条循环"
        fields(row, ("kind", "id", "base", "high", "equilibrium"), where=where)
        run_id = label(row["id"], where + " id")
        kind = label(row["kind"], where + " kind")
        if run_id in ids:
            raise ValueError(f"重复循环 ID {run_id}")
        if kind not in groups:
            raise ValueError(f"循环 {run_id} 的 kind 无效")
        ids.add(run_id)
        base, high, eq = (number(row[key], run_id + " " + key) for key in ("base", "high", "equilibrium"))
        if not base < eq < high:
            raise ValueError(f"循环 {run_id} 要求 base < equilibrium < high")
        rise, drop = eq - base, high - eq
        ratio = rise / drop if direction == "sample" else drop / rise
        number(ratio, run_id + " 自由容积比", positive=True)
        groups[kind].append(ratio)
        ledger.append({**row, "id": run_id, "kind": kind, "free_to_reference_ratio": ratio})

    for kind in ("blank", "standard", "sample"):
        if not groups[kind]:
            raise ValueError(f"缺少 {kind} 循环")
    if bool(groups["check"]) != (check is not None):
        raise ValueError("独立检验须同时提供 check_cm3 和 check 循环")

    blanks, standards = stats(groups["blank"]), stats(groups["standard"])
    empty_ratio = blanks["mean"]
    gap = empty_ratio - standards["mean"]
    if gap <= 0:
        raise ValueError("空白与标样无法标定正体积；核对填充方向、标准体积和压力")
    reference = number(standard / gap, "参考腔体积", positive=True)
    cell = number(reference * empty_ratio, "样品腔体积", positive=True)
    volumes, densities, check_volumes = [], [], []
    for row in ledger:
        # The ratio difference avoids subtracting two separately scaled cell volumes.
        volume = reference * (empty_ratio - row["free_to_reference_ratio"])
        row["displaced_cm3"] = volume
        if row["kind"] in ("sample", "check"):
            if not 0 < volume < cell:
                raise ValueError(f"循环 {row['id']} 的置换体积超出 (0, 样品腔体积)；核对输入")
            if row["kind"] == "sample":
                row["density_g_cm3"] = number(mass / volume, "骨架密度", positive=True)
                volumes.append(volume)
                densities.append(row["density_g_cm3"])
            else:
                row["error_from_check_cm3"] = volume - check
                check_volumes.append(volume)
    result = {
        "schema": "helium-cup/1", "name": name, "fill_first": direction,
        "pressure_assessment": pressure_assessment(ledger, direction, standard, mass, check, bound),
        "pressure_unit": unit, "mass_g": mass, "standard_cm3": standard,
        "calibration": {"blank_ratio": blanks, "standard_ratio": standards, "ratio_gap": gap,
                        "reference_cm3": reference, "empty_sample_cell_cm3": cell},
        "sample": {"skeletal_volume_cm3": stats(volumes),
                   "cycle_density_g_cm3": stats(densities),
                   "mass_over_mean_volume_g_cm3": mass / statistics.mean(volumes)},
        "cycles": ledger,
    }
    if check_volumes:
        result["check"] = {"known_cm3": check, "observed_cm3": stats(check_volumes),
                           "mean_error_cm3": statistics.mean(check_volumes) - check}
    return result


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复 JSON 字段 {key}")
        result[key] = value
    return result


def save_new(path, payload):
    # Link publishes only a closed, complete temporary file and refuses any existing name.
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                                     delete=False) as draft:
        temp = Path(draft.name)
        try:
            draft.write(payload)
            draft.close()
            os.link(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def print_summary(result):
    a = result["pressure_assessment"]
    print(f"{result['name']} · 压力误差界判定 {a['status']}", file=sys.stderr)
    if a["status"] == "bounded":
        low, high = a["mass_over_mean_volume_g_cm3_range"]
        print(f"质量 / 平均体积的密度界 [{low:.9g}, {high:.9g}] g/cm³", file=sys.stderr)
    if "check" in result:
        bias = result["check"]["mean_error_cm3"]
        comparison = a.get("check_comparison", "未取得可比较区间")
        print(f"独立检验球平均偏差 {bias:+.9g} cm³ · {comparison}", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description="用双腔等温循环计算骨架体积、密度和重复性。")
    parser.add_argument("run", type=Path, help="一个样品及其空白、标样的 JSON")
    parser.add_argument("-o", "--output", type=Path, help="保存为新 JSON 文件，默认输出到标准输出")
    parser.add_argument("--reading-error", type=float, help="每个压力读数最大绝对误差，与压力同单位。覆盖输入文件所设误差界。")
    parser.add_argument("--summary", action="store_true", help="另向标准错误显示误差界和独立检验球核对结果")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.run.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        if args.reading_error is not None and isinstance(data, dict):
            data["reading_error_bound"] = args.reading_error
        result = reduce_run(data)
        payload = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        if args.output:
            save_new(args.output, payload)
        else:
            sys.stdout.write(payload)
        if args.summary:
            print_summary(result)
        assessment = result["pressure_assessment"]
        if assessment["status"] == "indeterminate":
            print(f"helium-cup: 声明误差界内不可判定（{assessment['reason']}），点估计仅供追溯", file=sys.stderr)
            return 3
        return 0
    except (ValueError, OSError, ArithmeticError) as err:
        print(f"helium-cup: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
