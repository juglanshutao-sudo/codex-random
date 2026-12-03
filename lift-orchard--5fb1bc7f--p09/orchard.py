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
from format_io import atomic_text, read_json


def summary(cert):
    p, e = cert["problem"]["prime"], cert["problem"]["exponent"]
    counts = sum(row[2] for row in cert["families"])
    pending = sum(row[3] for row in cert["frontier"])
    print(f'{cert["status"]} | 模 {p}^{e} = {p**e} | 已证目标根 {counts} | '
          f'种子 {cert["seed_cursor"]}/{p} | 已展开 {len(cert["branches"])} | 待展开 {pending}')


def inspect(cert):
    summary(cert)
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
                               ("export","核验并导出完整目标根 CSV")):
        sub = subs.add_parser(command, help=help_text)
        sub.add_argument("input", type=Path, help="输入或证书 JSON")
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
            data = new(data)
        else:
            verify(data)
        if args.action in ("solve","resume"):
            advance(data, args.budget)
            with atomic_text(args.output) as out:
                json.dump(data, out, ensure_ascii=False, separators=(",",":"))
                out.write("\n")
        elif args.action == "inspect":
            inspect(data)
            return 0
        elif args.action == "export":
            if data["status"] != "complete":
                raise ValueError("仍有未完成的工作，请先 resume；只导出完整根集")
            spec = data["problem"]
            modulus = spec["prime"]**spec["exponent"]
            with atomic_text(args.output) as out:
                writer = csv.writer(out)
                writer.writerow(("modulus","residue"))
                for first, step, count in data["families"]:
                    writer.writerows((modulus, first+i*step) for i in range(count))
        summary(data)
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
