#!/usr/bin/env python3
"""Conway's two-rope classroom, for the command line and the print room."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

from conway import fraction, move, representative, show, untangle, words
from drawing import Diagram, draw, STATIONS
from papers import blind_sheet, document, replay_sheet


def dance(commands):
    diagram, value = Diagram(), (0, 1)
    records = []
    for i, cmd in enumerate([None] + list(commands)):
        if cmd:
            diagram.apply(i, cmd)
            value = move(value, cmd)
        rec = dict(step=i, command=cmd, fraction=list(value), holders=dict(diagram.holders))
        if cmd == "SWAP":
            x = diagram.crossings[-1]
            rec["crossing"] = {"over": x.over, "under": x.under}
        records.append(rec)
    return diagram, value, {"schema": "two-rope/1", "commands": commands, "trace": records}


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"


def save(path, content):
    # Replace only a complete UTF-8 artifact on the same filesystem.
    target = Path(path)
    name = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as f:
            name = f.name
            f.write(content)
        os.replace(name, target)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def replay(args):
    commands = words(args.word)
    if args.sheet and len(commands) > 32:
        raise ValueError("每份投影图谱最多 32 步；更长舞步可导出独立 SVG 或记录")
    if args.hide_values and args.json:
        raise ValueError("隐藏分数的练习不能同时导出答案记录")
    paths = [Path(p).resolve() for p in [args.sheet, args.svg, args.json] if p]
    if len(set(paths)) != len(paths):
        raise ValueError("各导出文件需要不同的路径")
    diagram, _, data = dance(commands)
    for path, payload in ((args.sheet, lambda: document("舞步图谱", replay_sheet(commands, args.hide_values))),
                          (args.svg, diagram.svg), (args.json, lambda: json_text(data))):
        if path:
            save(path, payload())
    print("步   口令     " + ("" if args.hide_values else "分数        ") + "NW NE SE SW    本步交叉")
    for r in data["trace"]:
        x = r.get("crossing")
        who = "  ".join(r["holders"][s] for s in STATIONS)
        val = "" if args.hide_values else f"{show(r['fraction']):12}"
        print(f"{r['step']:>3}  {r['command'] or 'START':9}{val}{who}      " +
              (f"{x['over']} 上跨 {x['under']}" if x else "—"))


def solve(args):
    start = fraction(args.fraction)
    commands = untangle(start)
    if args.card and args.model and Path(args.card).resolve() == Path(args.model).resolve():
        raise ValueError("图卡与标准图需要不同路径")
    model = draw(representative(start)).svg() if args.model else None
    if args.card:
        save(args.card, document("只看分数，指挥解缠", blind_sheet(start, commands)))
    if model:
        save(args.model, model)
    print(f"起始 {show(start)}")
    value = start
    for i, cmd in enumerate(commands, 1):
        value = move(value, cmd)
        print(f"{i:>3}  {cmd:8}  {show(value)}")
    print("STOP　0/1")


def compare(args):
    da, a, _ = dance(words(args.first))
    db, b, _ = dance(words(args.second))
    print(f"甲 {show(a)}（原图 {len(da.crossings)} 交叉）　乙 {show(b)}（原图 {len(db.crossings)} 交叉）")
    print("固定端点有理缠结等价" if a == b else "固定端点有理缠结不等价")


def check(args):
    if Path(args.record).stat().st_size > 2_000_000:
        raise ValueError("记录超过 2 MB")
    record = json.loads(Path(args.record).read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("schema") != "two-rope/1":
        raise ValueError("记录格式应为 two-rope/1")
    commands = record.get("commands")
    if (not isinstance(commands, list) or len(commands) > 1024 or
            any(c not in ("SWAP", "ROTATE") for c in commands)):
        raise ValueError("记录的 commands 必须是最多 1024 个标准口令的数组")
    _, value, canonical = dance(commands)
    if json_text(record) != json_text(canonical):
        raise ValueError("记录与复演不符，请核对分数、站位、步号与上下交叉")
    print(f"复演一致　{len(commands)} 步　终场 {show(value)}")


def main(argv):
    parser = argparse.ArgumentParser(description="四人两绳的分数舞台 · 离线演算与舞步印刷")
    cmds = parser.add_subparsers(required=True)
    p = cmds.add_parser("replay", help="逐步复演口令串；empty 表示空舞步")
    p.add_argument("word", help="如 SSRS 或带引号的 'SWAP SWAP ROTATE SWAP'")
    p.add_argument("--svg", metavar="FILE", help="导出本次原始绳图")
    p.add_argument("--sheet", metavar="HTML", help="导出可打印的分步图谱与标准代表")
    p.add_argument("--json", metavar="FILE", help="保存完整轨迹供 check 重开")
    p.add_argument("--hide-values", action="store_true", help="学生练习，隐藏分数与教师核对页")
    p.set_defaults(run=replay)
    p = cmds.add_parser("solve", help="只给起始分数，产生正向解缠口令")
    p.add_argument("fraction", help="如 1/2、-3/2、inf 或 0/1")
    p.add_argument("--card", metavar="HTML", help="制作独立的可打印指挥卡")
    p.add_argument("--model", metavar="SVG", help="从分数构造连分数标准代表的标端点绳图")
    p.set_defaults(run=solve)
    p = cmds.add_parser("compare", help="比较两份舞步的有理缠结等价性")
    p.add_argument("first")
    p.add_argument("second")
    p.set_defaults(run=compare)
    p = cmds.add_parser("check", help="从 JSON 重新演算，核对分数、站位与上下交叉")
    p.add_argument("record")
    p.set_defaults(run=check)
    # argparse recognizes negative integers but treats a negative ratio as a flag.
    if argv[:1] == ["solve"]:
        argv = [("−" + token[1:]) if re.fullmatch(r"-(?:[0-9]+/[+-]?[0-9]+|inf|∞)", token, re.I)
                else token for token in argv]
    args = parser.parse_args(argv)
    try:
        args.run(args)
    except (ValueError, OSError, RecursionError) as e:
        parser.exit(2, f"错误　{e}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
