#!/usr/bin/env python3
"""Boundary Twins · 离线核对 gbXML 热区边界"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
import xml.etree.ElementTree as ET

from audit import audit
from geometry import Overlay

LABELS = {
    "matched_interior":"双侧一致", "matched_single":"单侧一致", "missing_neighbor":"漏邻",
    "wrong_neighbor":"错邻", "unsupported_neighbor":"声明无覆盖", "partial":"部分覆盖",
    "ambiguous":"多义", "invalid_declaration":"声明无效", "unverified":"无法核实",
    "reused_exchange":"热交换面重叠", "invalid_surface":"几何无效", "type_conflict":"面类型冲突", "shade":"遮阳面",
}
CLEAN = {"matched_interior", "matched_single", "shade"}


def number(value):
    n = float(value)
    if not math.isfinite(n) or n < 0:
        raise argparse.ArgumentTypeError("应为非负有限数")
    return n


def write_atomic(path, value):
    tmp = None
    try:
        with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", newline="", delete=False) as f:
            tmp = Path(f.name)
            f.write(value)
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def csv_report(report):
    out = io.StringIO(newline="")
    fields = ["surface","surface_type","status","declared","geometry_rooms","area_m2","common_residual_m2",
              "room","source","side","covered_m2","residual_m2","shell_m2","thermal_m2","flags","exchange_overlaps"]
    writer = csv.DictWriter(out, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    pair_index = {}
    for pair in report.get("exchange_overlaps", []):
        for sid in pair["surfaces"]:
            pair_index.setdefault(sid, []).append(pair)
    for result in report["surfaces"]:
        shared = {**result, **{k: json.dumps(result.get(k, []), ensure_ascii=False)
                               for k in ("flags","declared","geometry_rooms")}}
        shared["exchange_overlaps"] = json.dumps(pair_index.get(result["surface"], []), ensure_ascii=False)
        room_ids = dict.fromkeys([*result["rooms"], *result["declared"]])
        for room in room_ids or [""]:
            extent = result["rooms"].get(room, {})
            if room in result["declared"] and room not in report["spaces"]:
                extent = {"source": "unknown_space_id"}
            writer.writerow({**shared, "room":room, **extent})
    return out.getvalue()


def display(report, args):
    print(f"Boundary Twins  |  {report['input_name']}  |  {len(report['spaces'])} 个空间 · {len(report['surfaces'])} 个表面")
    print("  ".join(f"{LABELS[k]} {n}" for k,n in report["summary"].items()))
    if args.surface:
        records = [r for r in report["surfaces"] if r["surface"] == args.surface]
        if not records:
            raise ValueError(f"没有找到 Surface {args.surface!r}")
    else:
        records = [r for r in report["surfaces"] if not args.issues or r["status"] not in CLEAN]
    print("Surface\t结果\t声明房间\t几何房间")
    for row in records:
        print(f"{row['surface']}\t{LABELS[row['status']]}\t{','.join(row['declared']) or '—'}\t{','.join(row['geometry_rooms']) or '—'}")
        if args.surface:
            print(f"  面积 {row['area_m2']} m²   标记 {', '.join(row['flags']) or '—'}")
            for room, e in row["rooms"].items():
                print(f"  {room}  室内方向 {e['side']}  采用 {e['source']}  覆盖 {e['covered_m2']:.6f} m²  残余 {e['residual_m2']:.6f} m²"
                      f"  热边界 {e['thermal_m2']:.6f} m²  壳面 {e['shell_m2']:.6f} m²")
            if row["common_residual_m2"] is not None:
                print(f"  双侧共同覆盖 {row['common_m2']:.6f} m²  双侧残余 {row['common_residual_m2']:.6f} m²")
            if row.get("error"):
                print("  " + row["error"])
    if "exchange_area" in report:
        info = report["exchange_area"]
        print(f"可核实双侧热交换面积（全模型）  逐面合计 {info['raw_m2']:.6f} m²  "
              f"重复计入 {info['repeated_m2']:.6f} m²  去重后 {info['unique_m2']:.6f} m²")
        for pair in report["exchange_overlaps"]:
            if args.surface and args.surface not in pair["surfaces"]:
                continue
            kind = "整面重复" if pair["kind"] == "full" else "部分重叠"
            print(f"  ! {kind}  {' / '.join(pair['surfaces'])}  房间 {', '.join(pair['rooms'])}  "
                  f"重用面积 {pair['repeated_m2']:.6f} m²")
    for owner, kind, msg in report["diagnostics"]:
        print(f"  ! {owner}  {kind}  {msg}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    scan = sub.add_parser("scan", help="读取并校核 gbXML")
    show = sub.add_parser("show", help="重新打开导出的 JSON 报告")
    for cmd in (scan, show):
        cmd.add_argument("input", type=Path)
        cmd.add_argument("--surface", help="显示指定 Surface 的面积、方向和标记")
        cmd.add_argument("--issues", action="store_true", help="仅列出需检查的面")
    scan.add_argument("--plane-m", type=number, default=.001, help="双向点到平面公差，米，默认 0.001")
    scan.add_argument("--angle-deg", type=number, default=.1, help="平行法线的最大夹角，度，默认 0.1")
    scan.add_argument("--area-m2", type=number, default=.000001, help="显著交集、完整覆盖的面积公差，平方米")
    scan.add_argument("--shell-default", choices=("auto","root","Meters"), default="auto")
    scan.add_argument("--json", type=Path, help="输出可重开的 JSON 报告")
    scan.add_argument("--csv", type=Path, help="导出每面每空间一行的 CSV")
    scan.add_argument("--fail-on-issues", action="store_true", help="存在诊断或异常面时返回 1")
    args = parser.parse_args()
    try:
        if args.action == "show":
            report = json.loads(args.input.read_text(encoding="utf-8"))
            if not isinstance(report, dict) or report.get("format") != "boundary-twins/1":
                raise ValueError("不是 Boundary Twins v1 报告")
        else:
            if args.angle_deg >= 90:
                raise ValueError("--angle-deg 应小于 90")
            paths = [p.resolve() for p in (args.input,args.json,args.csv) if p is not None]
            if len(set(paths)) != len(paths):
                raise ValueError("输入、JSON 与 CSV 需要不同的路径")
            data = args.input.read_bytes()
            overlay = Overlay()
            try:
                report = audit(data, args, overlay)
            finally:
                overlay.close()
            report.update(input_name=args.input.name, input_sha256=hashlib.sha256(data).hexdigest())
            if args.json:
                write_atomic(args.json, json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)+"\n")
            if args.csv:
                write_atomic(args.csv, csv_report(report))
        display(report, args)
        if args.action == "scan" and args.fail_on_issues:
            return int(bool(report["diagnostics"] or set(report["summary"])-CLEAN))
        return 0
    except (ValueError, RuntimeError, OSError, ET.ParseError, KeyError, TypeError) as exc:
        print(f"Boundary Twins 输入/处理错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
