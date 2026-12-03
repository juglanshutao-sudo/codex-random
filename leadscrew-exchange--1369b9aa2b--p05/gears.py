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
LEGACY = "leadscrew-exchange/1"
ORDERED = "leadscrew-exchange/2"
VERSION = "leadscrew-exchange/3"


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
class Machine:
    slots: dict
    module: F | None
    centers: dict

    @classmethod
    def parse(cls, obj):
        require(isinstance(obj, dict) and obj and
                set(obj) <= {"slots", "module_mm", "centers_mm"},
                "machine 可包含 slots，或同时填写 module_mm 和 centers_mm")
        slots = obj.get("slots", {})
        require(isinstance(slots, dict) and set(slots) <= set("ABCD"), "轴位限 A、B、C、D")
        require("slots" not in obj or slots, "slots 至少指定一个轴位")
        allowed = {}
        for slot, teeth in slots.items():
            require(isinstance(teeth, list) and teeth and
                    all(type(t) is int and 1 <= t <= 10000 for t in teeth),
                    f"{slot} 需要非空整数齿数清单")
            allowed[slot] = set(teeth)
        require(("module_mm" in obj) == ("centers_mm" in obj),
                "给出中心距时必须同时给出模数 module_mm")
        module = positive(obj["module_mm"], "齿轮模数") if "module_mm" in obj else None
        centers = obj.get("centers_mm", {})
        require(isinstance(centers, dict) and set(centers) <= {"AD", "AB", "CD"},
                "中心距位置限 AD、AB、CD")
        require(module is None or centers, "centers_mm 至少填写一项")
        bounds = {}
        for mesh, interval in centers.items():
            require(isinstance(interval, list) and len(interval) == 2,
                    f"{mesh} 需要两个中心距端点")
            lower, upper = [positive(v, f"{mesh} 中心距") for v in interval]
            require(lower <= upper, f"{mesh} 的中心距下限不可大于上限")
            bounds[mesh] = lower, upper
        return cls(allowed, module, bounds)

    def distances(self, layout):
        if self.module is None:
            return {}
        meshes = ("AD",) if len(layout) == 2 else ("AB", "CD")
        return {mesh: self.module * (a + b) / 2 for mesh, a, b
                in zip(meshes, layout[::2], layout[1::2])}

    def allows(self, layout):
        positions = "AD" if len(layout) == 2 else "ABCD"
        if any(slot in self.slots and t not in self.slots[slot] for slot, t in zip(positions, layout)):
            return False
        for mesh, actual in self.distances(layout).items():
            if mesh in self.centers:
                lower, upper = self.centers[mesh]
                if not lower <= actual <= upper:
                    return False
        return True


@dataclass
class Job:
    name: str
    leadscrew: F
    target: F
    length: F
    stock: dict
    machine: Machine | None

    @classmethod
    def parse(cls, data):
        keys = ["name", "leadscrew", "target", "length_mm", "gears"]
        require(isinstance(data, dict), "工件应为 JSON 对象")
        machine = None
        if "machine" in data:
            keys.append("machine")
            machine = Machine.parse(data["machine"])
        fields(data, keys, "工件")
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
                   positive(data["length_mm"], "检验长度"), stock, machine)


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


def arrangements(teeth):
    choices = [list(teeth)]
    if len(teeth) == 4 and teeth[:2] != teeth[2:]:
        choices.append(list(teeth[2:] + teeth[:2]))
    return choices


def feasible(job, mode):
    for teeth, ratio in candidates(job.stock, mode):
        if job.machine:
            layouts = [x for x in arrangements(teeth) if job.machine.allows(x)]
            if layouts:
                yield teeth, ratio, layouts
        else:
            yield teeth, ratio, None


def build(data, mode, limit, pick, layout=1, *, version=VERSION):
    job = Job.parse(data)
    require(version == VERSION or not job.machine, "旧格式工单不支持 machine")
    require(mode in ("all", "simple", "compound"), "模式应为 all、simple 或 compound")
    require(type(limit) is int and 1 <= limit <= 100, "显示数须为 1–100")
    require(type(pick) is int and 1 <= pick <= limit, "选中序号需在显示数范围内")
    ratio_target = job.target / job.leadscrew
    ranked = nsmallest(limit, feasible(job, mode),
                       key=lambda item: (abs(item[1] - ratio_target), len(item[0]), item[0]))
    require(ranked, "当前库存、轴位约束及模式没有方案。请核对挂轮、中心距范围或切换 all 模式。")
    require(pick <= len(ranked), f"实际只有 {len(ranked)} 条候选，请减小选中序号")
    rows = []
    for teeth, ratio, layouts in ranked:
        pitch = job.leadscrew * ratio
        relative = pitch / job.target - 1
        rows.append(dict(gears=layouts[0] if layouts else list(teeth), ratio=str(ratio), pitch_mm=str(pitch),
                         tpi=str(INCH / pitch), error_ppm=str(relative * 1000000),
                         drift_mm=str(job.length * relative)))
        if version != LEGACY:
            rows[-1]["layouts"] = layouts or arrangements(teeth)
    order = dict(format=version, job=data, mode=mode, limit=limit, selected=pick, rows=rows)
    if version != LEGACY:
        choices = rows[pick - 1]["layouts"]
        require(type(layout) is int and 1 <= layout <= len(choices),
                f"所选组合有 {len(choices)} 种安装次序，请选择有效的 --layout")
        order["layout"] = layout
    return order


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
    require(isinstance(order, dict) and order.get("format") in (LEGACY, ORDERED, VERSION), "未知工单版本")
    expected = ["format", "job", "mode", "limit", "selected", "rows"]
    if order["format"] != LEGACY:
        expected.append("layout")
    fields(order, expected, "已保存工单")
    fresh = build(order["job"], order["mode"], order["limit"], order["selected"],
                  order.get("layout", 1), version=order["format"])
    require(order == fresh, "工单行与原始参数重新计算的结果不符。请检查数据或重新生成。")
    return order


def mesh_label(teeth):
    return " × ".join(f"{a}→{b}" for a, b in zip(teeth[::2], teeth[1::2]))


def display(order):
    job = Job.parse(order["job"])
    print(job.name)
    print(f"丝杠 {job.leadscrew} mm/r  ·  目标 {job.target} mm/r  ·  检验长度 {job.length} mm")
    if job.machine:
        for slot, teeth in sorted(job.machine.slots.items()):
            print(f"轴位 {slot} 可用齿数  " + ", ".join(map(str, sorted(teeth))))
        for mesh, (lo, hi) in sorted(job.machine.centers.items()):
            print(f"{mesh} 中心距窗口  {lo}–{hi} mm  ·  模数 {job.machine.module} mm")
    print("序号  传动（主动→从动）          实际 mm/r        误差 ppm        累积偏差 mm")
    for index, row in enumerate(order["rows"], 1):
        flag = "*" if index == order["selected"] else " "
        print(f"{flag}{index:3}  {mesh_label(row['gears']):<24} {float(F(row['pitch_mm'])):>11.7f}"
              f" {float(F(row['error_ppm'])):>14.3f} {float(F(row['drift_mm'])):>16.6f}")
        for n, layout in enumerate(row.get("layouts", []), 1):
            chosen = index == order["selected"] and n == order["layout"]
            print(f"      {index}.{n}  {mesh_label(layout)}" + ("  ← 选定装法" if chosen else ""))
    row = order["rows"][order["selected"] - 1]
    exact = "精确匹配" if F(row["error_ppm"]) == 0 else "近似匹配"
    print(f"选定 {order['selected']}  ·  {exact}  ·  比值 {row['ratio']}  ·  {row['tpi']} TPI")
    if job.machine:
        selected = row["layouts"][order["layout"] - 1]
        for mesh, distance in job.machine.distances(selected).items():
            print(f"选定装法 {mesh} 标准中心距 {distance} mm")
    print("按单线螺纹、主轴前置比 1 计算。请依据机床规格核对齿轮模数、挂架行程及惰轮。")


def export(rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    legacy = rows["format"] == LEGACY
    writer.writerow(["rank", *([] if legacy else ["layout"]), "selected", "driver1", "driven1", "driver2", "driven2",
                     "ratio", "pitch_mm", "tpi", "error_ppm", "drift_mm"])
    for i, r in enumerate(rows["rows"], 1):
        for n, layout in enumerate(r.get("layouts", [r["gears"]]), 1):
            parts = (layout + ["", ""])[:4]
            selected = i == rows["selected"] and n == rows.get("layout", 1)
            writer.writerow([i, *([] if legacy else [n]), int(selected), *parts, r["ratio"], r["pitch_mm"],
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
    plan.add_argument("--layout", type=int, default=1, help="选中组合的实际安装次序编号")
    plan.add_argument("--save", type=Path, help="保存可复核工单 JSON")
    reopen = commands.add_parser("show", help="重新计算并查看已保存工单")
    reopen.add_argument("order", type=Path)
    tab = commands.add_parser("csv", help="核对工单并导出含精确分数的挂轮表")
    tab.add_argument("order", type=Path)
    tab.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            order = build(read(args.job), args.mode, args.limit, args.pick, args.layout)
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
