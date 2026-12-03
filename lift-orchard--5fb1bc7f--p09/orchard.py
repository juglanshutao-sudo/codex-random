#!/usr/bin/env python3
"""Lift Orchard 的命令行入口。"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

from checker import verify
from engine import new, advance
from format_io import COVER_FORMAT, atomic_text, read_json


def count_bounds(cert):
    """尚未排除的目标剩余类形成互不相交的细化圆柱。"""
    p, e = cert["problem"]["prime"], cert["problem"]["exponent"]
    if cert["format"] == COVER_FORMAT:
        complete = cert["status"] == "complete"
        return {"status":cert["status"], "lower":cert["root_count"] if complete else 0,
                "upper":cert["root_count"] if complete else p**e, "exact":complete,
                "method":"constant-function", "pending_certificates":int(not complete)}
    lower = sum(count for first,step,count in cert["families"])
    pending = Counter()
    for level, first, step, count in cert["frontier"]:
        pending[level] += count
    unscanned = p - cert["seed_cursor"]
    upper = lower + unscanned * p**(e-1)
    upper += sum(count*p**(e-level) for level,count in pending.items())
    return {"status":cert["status"], "lower":lower, "upper":upper, "exact":lower == upper,
            "unscanned_seeds":unscanned, "pending_by_level":dict(sorted(pending.items()))}


def summary(cert):
    p, e = cert["problem"]["prime"], cert["problem"]["exponent"]
    if cert["format"] == COVER_FORMAT:
        count = cert["root_count"]
        message = f"精确根数 {count}" if count is not None else "整域见证待提交"
        print(f'{cert["status"]} | 模 {p}^{e} | {message}')
        return
    counts = sum(row[2] for row in cert["families"])
    pending = sum(row[3] for row in cert["frontier"])
    print(f'{cert["status"]} | 模 {p}^{e} = {p**e} | 已证目标根 {counts} | '
          f'种子 {cert["seed_cursor"]}/{p} | 已展开 {len(cert["branches"])} | 待展开 {pending}')


def inspect(cert):
    summary(cert)
    if cert["format"] == COVER_FORMAT:
        witness = cert["coverage"]
        if witness is not None:
            print(f'所有整数输入的目标模余数均为 {witness["residue"]}')
            if witness["first_empty_level"] is None:
                print("从模 p 到目标层，每一层的全部剩余类都是根。")
            else:
                k = witness["first_empty_level"]
                print(f"首个空层 {k}；更低各层取全部剩余类，此层起均无根。")
        return
    bounds = count_bounds(cert)
    print(f'目标根数区间 [{bounds["lower"]}, {bounds["upper"]}]；未扫种子 {bounds["unscanned_seeds"]}')
    if bounds["pending_by_level"]:
        print("待处理父根按层计数", dict(bounds["pending_by_level"]))
    print("模 p 已发现的根", cert["seeds"])
    groups = Counter((w["level"], w["kind"]) for w in cert["branches"])
    print("父层   唯一   全部分裂   消亡")
    for level in sorted({k for k,kind in groups}):
        print(f"{level:4d} {groups[level,'unique']:6d} {groups[level,'all']:10d} {groups[level,'dead']:6d}")
    dead = next((w for w in cert["branches"] if w["kind"] == "dead"), None)
    if dead:
        print(f'首个消亡见证：层 {dead["level"]}，根 {dead["root"]}，商余数 {dead["q"]}，导数余数 {dead["d"]}')
    for start, step, count in cert["families"][:12]:
        print(f"根族 {start} + {step}·j，0 ≤ j < {count}")
    if len(cert["families"]) > 12:
        print(f'显示前 12 族，共 {len(cert["families"])} 族；完整数据见证书。')


def main(argv=None):
    parser = argparse.ArgumentParser(description="逐层生成和独立验证模素数幂的有限根树")
    subs = parser.add_subparsers(dest="action", required=True)
    for command, help_text in (("solve","从输入开始"), ("resume","核验并续跑"),
                               ("verify","独立核验证书"), ("inspect","核验并查阅逐层摘要"),
                               ("count","核验并给出目标根数上下界 JSON"), ("export","核验并导出完整目标根 CSV")):
        sub = subs.add_parser(command, help=help_text)
        sub.add_argument("input", type=Path, help="输入或证书 JSON")
        if command == "solve":
            sub.add_argument("--strategy", choices=("auto","tree"), default="auto",
                             help="auto 自动识别目标模数下的常值函数，tree 保留逐父根证书")
        if command == "export":
            sub.add_argument("--layout", choices=("auto","residues","families"), default="auto",
                             help="auto 对超过一百万个根的整域证书导出根族；residues 每根一行；families 每族一行")
        if command in ("solve","resume","export"):
            sub.add_argument("-o","--output", required=True, type=Path, help="输出路径")
        if command in ("solve","resume"):
            sub.add_argument("--budget", type=int, default=1000, help="本次增加的工作单位，默认 1000")
    args = parser.parse_args(argv)
    try:
        if args.action in ("solve","export") and args.input.resolve() == args.output.resolve():
            raise ValueError("该命令的输入与输出路径必须不同")
        data = read_json(args.input)
        if args.action == "solve":
            data = new(data, strategy=args.strategy)
        else:
            verify(data)
        if args.action in ("solve","resume"):
            advance(data, args.budget)
            with atomic_text(args.output) as out:
                json.dump(data, out, ensure_ascii=False, separators=(",",":"))
                out.write("\n")
        elif args.action == "count":
            print(json.dumps(count_bounds(data), ensure_ascii=False))
            return 0
        elif args.action == "inspect":
            inspect(data)
            return 0
        elif args.action == "export":
            if data["status"] != "complete":
                raise ValueError("仍有未完成的工作，请先 resume；只导出完整根集")
            spec = data["problem"]
            modulus = spec["prime"]**spec["exponent"]
            layout = args.layout
            if layout == "auto":
                large_cover = data["format"] == COVER_FORMAT and data["root_count"] > 1_000_000
                layout = "families" if large_cover else "residues"
            with atomic_text(args.output) as out:
                writer = csv.writer(out)
                if layout == "families":
                    writer.writerow(("modulus","first","step","count"))
                    writer.writerows((modulus,*family) for family in data["families"])
                else:
                    writer.writerow(("modulus","residue"))
                    for first, step, count in data["families"]:
                        writer.writerows((modulus, first+i*step) for i in range(count))
            print(f"CSV {layout}")
        summary(data)
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
