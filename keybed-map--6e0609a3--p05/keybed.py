#!/usr/bin/env python3
"""Export SFZ key/velocity coverage or explain a single note."""
import argparse
import csv
import json
import math
import sys

from coverage_map import rectangles, totals
from sfzmap import candidates, integer, note, parse


def interval(value, conversion):
    ends = value.split("..")
    if len(ends) != 2:
        raise ValueError("范围写作 LOW..HIGH，例如 C4..C5")
    lo, hi = map(conversion, ends)
    if lo > hi:
        raise ValueError(f"范围起点大于终点 {value}")
    return lo, hi


def vel(value):
    return integer(value, 1, 127)


def context(args):
    cc = {}
    for pair in args.cc:
        parts = pair.split("=")
        if len(parts) != 2:
            raise ValueError("CC 写作 NUMBER=VALUE")
        idx, val = (integer(x, 0, 127) for x in parts)
        if idx in cc:
            raise ValueError(f"CC{idx} 重复")
        cc[idx] = val
    if args.rand is not None and not (math.isfinite(args.rand) and 0 <= args.rand < 1):
        raise ValueError("--rand 需要在 [0,1) 内")
    if args.strike is not None and args.strike < 1:
        raise ValueError("--strike 从 1 开始")
    if args.phrase and args.event != "attack":
        raise ValueError("--phrase 仅适用于 attack")
    return dict(event=args.event, cc=cc, rand=args.rand, strike=args.strike, phrase=args.phrase)


def report(args):
    ctx = context(args)
    if args.command == "probe":
        k, v = note(args.key), vel(args.velocity)
        keys, velocities = (k, k), (v, v)
    else:
        keys = interval(args.keys, note)
        velocities = interval(args.velocities, vel)
    regions = parse(args.file)
    zones, conditions = candidates(regions, ctx)
    spans = rectangles(zones, keys, velocities)
    rows = [r.describe() for r in regions]
    for r in rows:
        r["eligible"] = r["id"] in conditions
        r["unresolved"] = conditions.get(r["id"], [])
    if args.command == "probe":
        hit_ids = set(spans[0]["possible"] + spans[0]["definite"])
        rows = [row for row in rows if row["id"] in hit_ids]
    return dict(schema="keybed-map/1", command=args.command, input=args.file, context=ctx,
                domain=dict(keys=keys, velocities=velocities), totals=totals(spans),
                rectangles=spans, regions=rows)


LABELS = dict(gap="空区", single="单区", layer="确定叠层", conditional="仅有条件区")


def show(data, mode):
    if mode == "json":
        print(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))
        return
    if mode == "csv":
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(("key_min", "key_max", "velocity_min", "velocity_max", "status", "definite", "possible"))
        for r in data["rectangles"]:
            out.writerow([*r["keys"], *r["velocities"], r["status"],
                          " ".join(map(str, r["definite"])), " ".join(map(str, r["possible"]))])
        return
    ctx = data["context"]
    print(f"{data['input']}  |  {ctx['event']}  |  " +
          "  ".join(f"{LABELS[k]} {n}" for k,n in data["totals"].items()))
    print("键区       力度       状态         确定区域     待定区域")
    for r in data["rectangles"]:
        def span(field):
            a,b = r[field]
            return str(a) if a == b else f"{a}..{b}"
        ids = lambda xs: ",".join(map(str, xs)) or "—"
        print(f"{span('keys'):<10} {span('velocities'):<10} {LABELS[r['status']]:<8} "
              f"{ids(r['definite']):<12} {ids(r['possible'])}")
    if data["regions"]:
        print("\n采样区域及来源")
    for r in data["regions"]:
        where = f"{r['file']}:{r['line']}"
        print(f"  #{r['id']} {r['sample']}  ({where})", end="")
        if not r["eligible"]:
            print("  当前事件/条件不匹配", end="")
        if r["unresolved"]:
            print("  待定 " + ", ".join(r["unresolved"]), end="")
        print()
        if data["command"] == "probe":
            for key, p in r["provenance"].items():
                print(f"     {key} ← <{p['scope']}> {p['opcode']}={p['value']}  {p['file']}:{p['line']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="检查 SFZ 采样区的按键、力度、叠层与触发条件。")
    subs = parser.add_subparsers(dest="command", required=True)
    audit = subs.add_parser("audit", help="检查指定矩形音域")
    audit.add_argument("--keys", default="0..127", metavar="LOW..HIGH")
    audit.add_argument("--velocities", default="1..127", metavar="LOW..HIGH")
    probe = subs.add_parser("probe", help="查看单音触发与参数来源")
    for child in [audit, probe]:
        child.add_argument("file", help="SFZ 文件")
        child.add_argument("--event", choices=["attack", "release", "release_key"], default="attack")
        child.add_argument("--phrase", choices=["first", "legato"], help="当前乐句的按键状态")
        child.add_argument("--cc", action="append", default=[], metavar="N=V")
        child.add_argument("--rand", type=float, help="固定这次触发的随机值，[0,1)")
        child.add_argument("--strike", type=int, help="假定各区域同步的从 1 开始的候选触发次数")
        child.add_argument("--format", choices=["text", "json", "csv"], default="text")
    probe.add_argument("key", help="MIDI 序号或音名（C4=60）")
    probe.add_argument("velocity", help="原始按键力度 1..127")
    args = parser.parse_args(argv)
    try:
        show(report(args), args.format)
    except BrokenPipeError:
        return 0
    except (ValueError, OSError) as exc:
        print(f"keybed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
