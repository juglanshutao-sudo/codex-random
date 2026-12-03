#!/usr/bin/env python3
"""Overlap Forge command line."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from checker import verify
from completion import complete
from spec import read_json, require


def as_json(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def save(obj, destination, source):
    if destination is None:
        sys.stdout.write(as_json(obj))
        return
    target = Path(destination)
    require(target.resolve() != Path(source).resolve(), "输出路径与输入相同")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(as_json(obj), encoding="utf-8")
        os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)


def explain(rep):
    def name(w):
        return json.dumps(w, ensure_ascii=False) if w else "ε"

    def display_path(w, steps):
        fragments = [name(w)]
        for rule, offset in steps:
            r = rep["rules"][rule-1]
            w = w[:offset] + r["rhs"] + w[offset+len(r["lhs"]):]
            fragments.append(f"—R{rule}@{offset}→ {name(w)}")
        return " ".join(fragments)

    print(f"结果 {rep['status']} / {rep['reason']}")
    for i, r in enumerate(rep["rules"], 1):
        origin = f"等式 {r['equation']}" if "equation" in r else f"第 {r['round']} 轮分歧"
        print(f"R{i}  {name(r['lhs'])} → {name(r['rhs'])}   （{origin}）")
    for i, r in enumerate(rep["rounds"], 1):
        print(f"第 {i} 轮  已检查 {len(r['visits'])} 个峰  {r['stop']}")
        if r["stop"] == "closed":
            continue
        if r["stop"] == "peaks":
            pending = r["pending"]
            print("  尚待检查", name(pending["word"]), pending["arms"])
            continue
        v = r["visits"][-1]
        for arm, trace in zip(v["arms"], v["traces"]):
            print(" ", display_path(v["word"], [arm, *trace]))
    for q in rep["queries"]:
        print(f"查询 {q['status']}  {display_path(q['word'], q['trace'])}")


def main():
    parser = argparse.ArgumentParser(description="有界字符串重写补全与证书回放")
    modes = parser.add_subparsers(dest="mode", required=True)
    run = modes.add_parser("run", help="补全输入等式并输出 JSON 证书")
    run.add_argument("input")
    run.add_argument("-o", "--output")
    for mode in ("verify", "explain"):
        cmd = modes.add_parser(mode, help="核对证书" if mode == "verify" else "核对并展示分歧与查询")
        cmd.add_argument("report")
        cmd.add_argument("--against", help="与另存的原始输入比对")
    args = parser.parse_args()
    try:
        if args.mode == "run":
            save(complete(read_json(args.input)), args.output, args.input)
        else:
            rep = read_json(args.report)
            result = verify(rep, read_json(args.against) if args.against else None)
            if args.mode == "verify":
                print(as_json(result), end="")
            else:
                explain(rep)
    except (ValueError, OSError, RecursionError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
