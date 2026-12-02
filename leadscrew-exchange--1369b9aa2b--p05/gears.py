#!/usr/bin/env python3
"""本地车床挂轮工单。Python 3.10+，标准库。"""
import argparse
import csv
import io
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from fractions import Fraction as F
from heapq import nsmallest
from pathlib import Path

INCH = F(127, 5)
VERSION = "leadscrew-exchange/1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, label):
    require(isinstance(obj, dict), f"{label} 应为 JSON 对象")
    keys = set(required)
    require(set(obj) == keys, f"{label} 需要以下字段：{', '.join(required)}")


def positive(value, label):
    raw = str(value)
    require(re.fullmatch(r"\d{1,12}(?:\.\d{1,12}|/\d{1,12})?", raw), f"{label} 应为正整数、十进制数或分数")
    try:
        number = F(raw)
    except ZeroDivisionError:
        raise ValueError(f"{label} 的分母不可为零") from None
    require(number > 0, f"{label} 必须大于零")
    return number


def lead(value, label):
    fields(value, ["value", "unit"], label)
    require(value["unit"] in ("mm", "tpi"), f"{label} 单位须为 mm 或 tpi")
    number = positive(value["value"], label)
    return INCH / number if value["unit"] == "tpi" else number


@dataclass
class Job:
    name: str
    leadscrew: F
    target: F
    length: F
    stock: dict

    @classmethod
    def parse(cls, data):
        fields(data, ["name", "leadscrew", "target", "length_mm", "gears"], "工件")
        require(isinstance(data["name"], str) and 0 < len(data["name"].strip()) <= 120
                and all(ch.isprintable() for ch in data["name"]), "name 应为 1–120 个可打印字符")
        require(isinstance(data["gears"], list) and 1 <= len(data["gears"]) <= 24,
                "gears 必须列出 1–24 种齿数")
        stock = {}
        for item in data["gears"]:
            fields(item, ["teeth", "count"], "库存行")
            teeth, count = item["teeth"], item["count"]
            require(type(teeth) is int and 1 <= teeth <= 10000, "teeth 应为 1–10000 的整数")
            require(type(count) is int and count >= 1, "count 应为正整数")
            require(teeth not in stock, f"{teeth} 齿重复，请合并件数")
            stock[teeth] = count
        return cls(data["name"], lead(data["leadscrew"], "丝杠"), lead(data["target"], "目标"),
                   positive(data["length_mm"], "检验长度"), stock)


def candidates(stock, mode):
    """Enumerate ordered meshes and canonical unordered pairs of meshes."""
    pairs = [(a, b) for a in sorted(stock) for b in sorted(stock)
             if a != b or stock[a] >= 2]
    if mode != "compound":
        for a, b in pairs:
            yield (a, b), F(a, b)
    if mode == "simple":
        return
    for i, (a, b) in enumerate(pairs):
        remaining = stock.copy()
        remaining[a] -= 1
        remaining[b] -= 1
        for c, d in pairs[i:]:
            if remaining[c] < 1 or remaining[d] < 1 + (c == d):
                continue
            yield (a, b, c, d), F(a * c, b * d)


def build(data, mode, limit, pick):
    job = Job.parse(data)
    require(mode in ("all", "simple", "compound"), "模式应为 all、simple 或 compound")
    require(type(limit) is int and 1 <= limit <= 100, "显示数须为 1–100")
    require(type(pick) is int and 1 <= pick <= limit, "选中序号需在显示数范围内")
    ratio_target = job.target / job.leadscrew
    ranked = nsmallest(limit, candidates(job.stock, mode),
                       key=lambda item: (abs(item[1] - ratio_target), len(item[0]), item[0]))
    require(ranked, "当前库存及模式没有方案。请添加库存或切换 all 模式。")
    require(pick <= len(ranked), f"实际只有 {len(ranked)} 条候选，请减小选中序号")
    rows = []
    for teeth, ratio in ranked:
        pitch = job.leadscrew * ratio
        relative = pitch / job.target - 1
        rows.append(dict(gears=list(teeth), ratio=str(ratio), pitch_mm=str(pitch),
                         tpi=str(INCH / pitch), error_ppm=str(relative * 1000000),
                         drift_mm=str(job.length * relative)))
    return dict(format=VERSION, job=data, mode=mode, limit=limit, selected=pick, rows=rows)


def read(path):
    def unique_keys(items):
        result = {}
        for key, val in items:
            require(key not in result, f"JSON 字段重复：{key}")
            result[key] = val
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys,
                      parse_float=str)


def atomic_write(path, text):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent,
                                         delete=False) as stream:
            temporary = stream.name
            stream.write(text)
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def verify(path):
    order = read(path)
    fields(order, ["format", "job", "mode", "limit", "selected", "rows"], "已保存工单")
    require(order["format"] == VERSION, "未知工单版本")
    fresh = build(order["job"], order["mode"], order["limit"], order["selected"])
    require(order == fresh, "工单行与原始参数重新计算的结果不符。请检查数据或重新生成。")
    return order


def mesh_label(teeth):
    return " × ".join(f"{a}→{b}" for a, b in zip(teeth[::2], teeth[1::2]))


def display(order):
    job = Job.parse(order["job"])
    print(job.name)
    print(f"丝杠 {job.leadscrew} mm/r  ·  目标 {job.target} mm/r  ·  检验长度 {job.length} mm")
    print("序号  传动（主动→从动）          实际 mm/r        误差 ppm        累积偏差 mm")
    for index, row in enumerate(order["rows"], 1):
        flag = "*" if index == order["selected"] else " "
        print(f"{flag}{index:3}  {mesh_label(row['gears']):<24} {float(F(row['pitch_mm'])):>11.7f}"
              f" {float(F(row['error_ppm'])):>14.3f} {float(F(row['drift_mm'])):>16.6f}")
    row = order["rows"][order["selected"] - 1]
    exact = "精确匹配" if F(row["error_ppm"]) == 0 else "近似匹配"
    print(f"选定 {order['selected']}  ·  {exact}  ·  比值 {row['ratio']}  ·  {row['tpi']} TPI")
    print("按单线螺纹、主轴前置比 1 计算。请依据机床规格核对齿轮模数、挂架行程及惰轮。")


def export(rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["rank", "selected", "driver1", "driven1", "driver2", "driven2",
                     "ratio", "pitch_mm", "tpi", "error_ppm", "drift_mm"])
    for i, r in enumerate(rows["rows"], 1):
        parts = (r["gears"] + ["", ""])[:4]
        writer.writerow([i, int(i == rows["selected"]), *parts, r["ratio"], r["pitch_mm"],
                         r["tpi"], r["error_ppm"], r["drift_mm"]])
    return out.getvalue()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="从工件与库存选配挂轮")
    plan.add_argument("job", type=Path)
    plan.add_argument("--mode", choices=["all", "simple", "compound"], default="all")
    plan.add_argument("--limit", type=int, default=8, help="保留 1–100 个方案")
    plan.add_argument("--pick", type=int, default=1, help="在保存的方案中选择第几项")
    plan.add_argument("--save", type=Path, help="保存可复核工单 JSON")
    reopen = commands.add_parser("show", help="重新计算并查看已保存工单")
    reopen.add_argument("order", type=Path)
    tab = commands.add_parser("csv", help="核对工单并导出含精确分数的挂轮表")
    tab.add_argument("order", type=Path)
    tab.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            order = build(read(args.job), args.mode, args.limit, args.pick)
            if args.save:
                require(args.save.resolve() != args.job.resolve(), "工单不能覆盖输入工件")
                atomic_write(args.save, json.dumps(order, ensure_ascii=False, indent=2) + "\n")
            display(order)
        elif args.command == "show":
            display(verify(args.order))
        else:
            require(args.output.resolve() != args.order.resolve(), "CSV 不能覆盖工单")
            atomic_write(args.output, export(verify(args.order)))
    except (ValueError, OSError) as exc:
        print(f"输入或保存错误：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
