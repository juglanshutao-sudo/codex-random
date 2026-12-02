#!/usr/bin/env python3
"""Gear Almanac: compile named day cycles and query their intersection."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys

from cycles import Conflict, Rule, combine
from maya import DAY_NAMES, EPOCH, MONTHS, named_rules


def integer(value):
    if type(value) is int:
        return value
    if isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+", value):
        return int(value)
    raise ValueError("需要十进制整数")


def civil(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须写作 YYYY-MM-DD")
    return date.fromisoformat(value)


def day(value, epoch):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        if epoch is None:
            raise ValueError("使用公历日期须先定义 epoch")
        return (civil(value) - epoch).days
    return integer(value)


def pairs(pairs_list):
    result = {}
    for key, value in pairs_list:
        if key in result:
            raise ValueError(f"重复字段 {key!r}")
        result[key] = value
    return result


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("需要 JSON 对象")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"缺少字段 {sorted(missing)}，未知字段 {sorted(extra)}")


def read_book(raw):
    obj = json.loads(raw, object_pairs_hook=pairs)
    fields(obj, ("rules",), ("epoch",))
    epoch = civil(obj["epoch"]) if "epoch" in obj else None
    if not isinstance(obj["rules"], list):
        raise ValueError("rules 须为数组")
    rules = []
    names = set()
    for index, item in enumerate(obj["rules"], 1):
        try:
            fields(item, ("name", "at", "every"))
            name = item["name"]
            if not isinstance(name, str) or not name.strip() or not name.isprintable():
                raise ValueError("name 须为可显示的非空名称")
            if name in names:
                raise ValueError(f"重复名称 {name!r}")
            rules.append(Rule(name, day(item["at"], epoch), integer(item["every"]), str(item["at"])))
            names.add(name)
        except ValueError as err:
            raise ValueError(f"规则 {index}：{err}") from err
    return epoch, rules


def point(tick, epoch):
    if tick is None:
        return None
    result = {"day": str(tick)}
    if epoch is not None:
        ordinal = epoch.toordinal() + tick
        valid = 1 <= ordinal <= date.max.toordinal()
        result["date"] = date.fromordinal(ordinal).isoformat() if valid else None
    return result


def witness(result):
    left, right, divisor = result.left, result.right, result.divisor
    def source(rule):
        return {"name": rule.name, "at": rule.source_at or str(rule.phase),
                "day": str(rule.phase), "every": str(rule.period)}

    return {
        "left": source(left),
        "right": source(right),
        "gcd": str(divisor),
        "difference": str(right.phase - left.phase),
        "remainder": str((right.phase - left.phase) % divisor),
    }


def query(epoch, rules, start, stop, offset, limit):
    if stop < start:
        raise ValueError("窗口终点早于起点")
    if offset < 0 or not 0 <= limit <= 1000:
        raise ValueError("offset 须非负，limit 范围为 0 至 1000")
    result = combine(rules)
    out = {"window": {"from": str(start), "to": str(stop)},
           "epoch": epoch.isoformat() if epoch else None}
    if isinstance(result, Conflict):
        return dict(out, status="conflict", count="0", witness=witness(result))
    count, first, last = result.window(start, stop)
    size = min(max(count - offset, 0), limit)
    hits = [point(first + (offset+i)*result.period, epoch) for i in range(size)]
    return dict(out, status="aligned", phase=str(result.phase), period=str(result.period),
                count=str(count), first=point(first, epoch), last=point(last, epoch),
                offset=str(offset), hits=hits)


def format_point(hit):
    if hit is None:
        return "无"
    return hit["day"] + ("  " + hit["date"] if hit.get("date") else "")


def report(out):
    if out["status"] == "conflict":
        w = out["witness"]
        left, right = w["left"], w["right"]
        origin = f"epoch     {out['epoch']}\n" if out["epoch"] else ""
        return (f"永久无交集    {left['name']} × {right['name']}\n"
                f"{origin}{left['name']}    {left['at']}  (t={left['day']})\n"
                f"{right['name']}    {right['at']}  (t={right['day']})\n"
                f"周期 {left['every']} 与 {right['every']} 的最大公约数为 {w['gcd']}。\n"
                f"锚点差 {right['day']} − ({left['day']}) = {w['difference']}，"
                f"除以 {w['gcd']} 的余数为 {w['remainder']}。")
    w = out["window"]
    lines = [f"相遇日    t ≡ {out['phase']} (mod {out['period']})",
             f"闭区间    [{w['from']}, {w['to']}]    共 {out['count']} 次",
             f"首日      {format_point(out['first'])}",
             f"末日      {format_point(out['last'])}"]
    if out["hits"]:
        lines.append("序号      相对日 / 公历（如可用）")
        for index, hit in enumerate(out["hits"], int(out["offset"]) + 1):
            lines.append(f"{index:<10}{format_point(hit)}")
    if out["hits"] and int(out["offset"]) + len(out["hits"]) < int(out["count"]):
        lines.append(f"续页      --offset {int(out['offset']) + len(out['hits'])}")
    return "\n".join(lines)


def main():
    # This local arithmetic CLI accepts exact decimal coordinates of any length.
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)
    p = argparse.ArgumentParser(
        description="合成多个日周期，查询闭区间并解释冲突",
        epilog="Tzolk’in：" + "、".join(DAY_NAMES) + "。Haab：" + "、".join(MONTHS) + "。")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("book", nargs="?", help="UTF-8 JSON 规则文件，- 从标准输入读取")
    source.add_argument("--round", nargs=2, metavar=("TZOLKIN", "HAAB"),
                        help="用两条尤卡坦历名查询，如 --round '4 Ajaw' '18 Sek'")
    p.add_argument("--from", dest="start", required=True, help="闭区间起点，相对日或公历")
    p.add_argument("--to", dest="stop", required=True, help="闭区间终点，相对日或公历")
    p.add_argument("--offset", type=integer, default=0, help="跳过前几次命中，默认 0")
    p.add_argument("--limit", type=integer, default=10, help="显示条数 0 至 1000，默认 10")
    p.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = p.parse_args()
    try:
        if args.round:
            epoch, rules = EPOCH, named_rules(*args.round)
        else:
            raw = sys.stdin.read() if args.book == "-" else Path(args.book).read_text(encoding="utf-8")
            epoch, rules = read_book(raw)
        out = query(epoch, rules, day(args.start, epoch), day(args.stop, epoch),
                    args.offset, args.limit)
        if args.round:
            out["calendar_round"] = {"tzolkin": args.round[0], "haab": args.round[1]}
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            if args.round:
                print(f"历轮      {args.round[0]} · {args.round[1]}")
            print(report(out))
    except (ValueError, OSError) as err:
        p.exit(2, f"历算输入错误：{err}\n")


if __name__ == "__main__":
    main()
