#!/usr/bin/env python3
"""编轮备料单 · 双侧 J-bend 测量、选型与采购。"""
import argparse
import csv
import json
import sys
import os
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from tempfile import NamedTemporaryFile

from workshop import SIDES, JobError, compare, load_stock, make_ticket, plan, purchase, read_json, remeasurement


SIDE_NAME = {"left": "左侧", "right": "右侧"}
STATUS_NAME = {"review": "待人工选择", "suggested": "可确认", "unavailable": "无合格规格"}


def json_out(data):
    print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))


def mm(value):
    if isinstance(value, dict):
        return f"{value['value']:g} ± {value['plus_minus']:g}"
    return f"{value:g}"


def plan_text(report):
    job = report["measurements"]
    print(f"编轮测量与选型   {job['job']}")
    print(f"{job['rim']}  /  {job['hub']}  /  {job['nipple']}")
    print(f"测量记录   {job['measured_by']}")
    print(f"ERD {mm(job['erd_mm'])} mm（目标辐条端点） · {job['rim_holes']} 孔 · {job['bore_correction']}")
    fit = job["fit_mm"]
    print(f"工单容许偏差   短 {fit['max_short']:g} mm / 长 {fit['max_long']:g} mm")
    for side in SIDES:
        result, data = report["sides"][side], job[side]
        low, high = result["range_mm"]
        print(f"\n{SIDE_NAME[side]}　{result['series']}　{STATUS_NAME[result['status']]}")
        print(f"  PCD {mm(data['pcd_mm'])} · 中心距 {mm(data['center_mm'])} · 孔径 {mm(data['bore_mm'])} mm"
              f" · {data['crosses']} 交叉 · 装车 {result['installed']} + 备用 {result['spares']}")
        print(f"  计算 {result['length_mm']:.3f} mm　测量范围 {low:.3f} … {high:.3f} mm")
        print(f"  可能最近规格   {', '.join(result['nearest_skus'])}")
        for item in result["stock"]:
            ok = item["sku"] in result["eligible_skus"]
            print(f"  {item['sku']}  {item['maker']} / {item['model']}  {item['length_mm']:g} mm"
                  f"　最坏短差 {item['short_worst_mm']:.3f} / 长差 {item['long_worst_mm']:.3f} mm"
                  f"　{'可选' if ok else '超限'}")
        print("  " + (f"建议 {result['suggested_sku']}" if result["suggested_sku"] else
                      "用 confirm 显式指定可选 SKU" if result["eligible_skus"] else "复核测量或补充相应规格"))
    print(f"\n工单与目录指纹  {report['digest']}")


def order_out(order, fmt):
    if fmt == "json":
        return json_out(order)
    job = order["plan"]["measurements"]
    decision = order["decision"]
    if fmt == "csv":
        keys = ["job", "approved_by", "approved_at", "digest", "series", "maker", "model", "sku", "length_mm",
                "left_qty", "right_qty", "spares", "qty"]
        writer = csv.DictWriter(sys.stdout, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        for row in order["lines"]:
            writer.writerow(dict(row, job=job["job"], approved_by=decision["approved_by"],
                                 approved_at=decision["approved_at"], digest=decision["digest"]))
        return
    print(f"辐条采购单   {job['job']}")
    print(f"轮圈 {job['rim']}　花鼓 {job['hub']}　辐帽 {job['nipple']}")
    print(f"确认人 {decision['approved_by']}　时间 {decision['approved_at']}")
    print()
    for line in order["lines"]:
        print(f"{line['sku']}   {line['maker']} / {line['model']}   {line['length_mm']:g} mm")
        print(f"  采购 {line['qty']} 根   左 {line['left_qty']} / 右 {line['right_qty']}（含备用 {line['spares']}）")
    total = sum(x["qty"] for x in order["lines"])
    print(f"\n合计 {total} 根   装车 {job['rim_holes']} + 备用 {total - job['rim_holes']}")
    for side in SIDES:
        result = order["plan"]["sides"][side]
        lo, hi = result["range_mm"]
        print(f"{SIDE_NAME[side]}　{result['length_mm']:.3f} mm [{lo:.3f}, {hi:.3f}]  →  {decision['choices'][side]}")
    print(f"测量记录   {job['measured_by']}")
    print(f"工单与目录指纹  {decision['digest']}")


@contextmanager
def output_file(args):
    if args.output is None:
        yield
        return
    target = args.output.resolve()
    for key in ("job", "stock", "ticket", "after"):
        path = getattr(args, key, None)
        if path and Path(path).resolve() == target:
            raise JobError("输出必须与输入文件分开")
    temporary = NamedTemporaryFile(mode="w", newline="", encoding="utf-8",
                                  dir=target.parent, delete=False)
    try:
        with temporary, redirect_stdout(temporary):
            yield
        os.replace(temporary.name, target)
    finally:
        Path(temporary.name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, description in [("remeasure", "比较逐项重测对公差与选型的影响"), ("plan", "测量并列出各侧的可购 SKU"), ("confirm", "签认待选规格并输出 JSON 确认单"),
                              ("order", "校验确认单并生成采购单"), ("compare", "比较原工单与改配件后的选型")]:
        sub = commands.add_parser(name, help=description, description=description)
        sub.add_argument("--output", type=Path, help="校验成功后原子写入此文件")
        sub.add_argument("job", help="测量工单 JSON")
        if name == "compare":
            sub.add_argument("after", help="变更后工单 JSON")
        sub.add_argument("stock", help="厂商规格 CSV")
        if name == "confirm":
            sub.add_argument("--by", required=True, help="确认人")
            for side in SIDES:
                sub.add_argument("--" + side, metavar="SKU", help=f"{SIDE_NAME[side]}选择")
        else:
            if name == "order":
                sub.add_argument("ticket", help="confirm 输出的 JSON")
            formats = ("text", "json", "csv") if name == "order" else ("text", "json")
            sub.add_argument("--format", choices=formats, default="text")
    args = parser.parse_args()
    try:
        stock = load_stock(args.stock)
        report = plan(read_json(args.job), stock)
        with output_file(args):
            if args.command == "remeasure":
                scenarios = remeasurement(report, stock)
                if args.format == "json":
                    json_out(scenarios)
                else:
                    print("逐项重测情景 · 假设该量严格等于当前中心读数")
                    for side, rows in scenarios.items():
                        print(SIDE_NAME[side])
                        for row in rows:
                            print(f"  {row['field']}：区间收窄 {row['shrink_mm']:.3f} mm，"
                                  f"建议料号 {row['suggested_sku'] or '仍须复核'}")
            elif args.command == "plan":
                json_out(report) if args.format == "json" else plan_text(report)
            elif args.command == "confirm":
                json_out(make_ticket(report, args.by, {s: getattr(args, s) for s in SIDES}))
            elif args.command == "order":
                order_out(purchase(report, read_json(args.ticket), stock), args.format)
            else:
                changes = compare(report, plan(read_json(args.after), stock))
                if args.format == "json":
                    json_out(changes)
                else:
                    print(f"备料变更   {changes['before_job']}  →  {changes['after_job']}")
                    for side, change in changes["sides"].items():
                        print(f"{SIDE_NAME[side]}  长度变化 {change['delta_mm']:+.3f} mm")
                        for key, name in (("before", "原"), ("after", "新")):
                            row = change[key]
                            print(f"  {name}  {row['series']} · {row['qty']} 根 · {STATUS_NAME[row['status']]} · "
                                  f"建议料号 {row['suggested_sku'] or '需经办人选择'} · "
                                  f"最近 {', '.join(row['nearest_skus']) or '无'} · "
                                  f"全区间合格 {', '.join(row['eligible_skus']) or '无'}")
    except (JobError, OSError, UnicodeError, json.JSONDecodeError, csv.Error) as exc:
        parser.exit(2, f"工单错误：{exc}\n")


if __name__ == "__main__":
    main()
