"""Chinese command-line workflow and report I/O."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from .basin import build_basin, check_basin
from .certify import certify
from .model import Invalid, Net, parse_json
from .replay import simulate, verify
from .search import explore


def dumps(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def write(path, data):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def graphviz(report):
    quote = lambda value: json.dumps(value, ensure_ascii=False)
    places = report["model"]["places"]
    lines = ["digraph reachability {", "  rankdir=LR;", "  node [shape=ellipse];"]
    for node in report["nodes"]:
        label = ", ".join(f"{p}={v}" for p, v in zip(places, node["marking"]) if v) or "∅"
        shape = "doublecircle" if node["deadlock"] else "ellipse"
        lines.append(f'  n{node["id"]} [label={quote(label)}, shape={shape}];')
        for reason, count in node["omitted"].items():
            if count:
                lines.append(f'  n{node["id"]} -> frontier [style=dashed, label="{reason} × {count}"];')
    if not report["complete"]:
        lines.append('  frontier [shape=box, style=dashed, label="未纳入的后继"];')
    for edge in report["edges"]:
        lines.append(f'  n{edge["from"]} -> n{edge["to"]} [label={quote(edge["via"])}];')
    return "\n".join(lines + ["}"]) + "\n"


def format_marking(places, values):
    return " ".join(f"{name}={n}" for name, n in zip(places, values))


def print_trace(places, steps, markings, start_label="初始"):
    for i, marking in enumerate(markings):
        action = start_label if i == 0 else steps[i - 1]
        print(f"  {i:>3}  {action}  →  {format_marking(places, marking)}")


def summarize(report):
    print(f"可达图{'完整' if report['complete'] else '截断'}  ·  {len(report['nodes'])} 个标识"
          f"  ·  {len(report['edges'])} 条已记录的触发边")
    if not report["complete"]:
        omitted = report["omissions"]
        print(f"未纳入后继的触发边  深度上限 {omitted['depth']}  状态上限 {omitted['states']}")
    for kind, label in [("deadlock", "死锁"), ("target", "目标")]:
        result = report[kind]
        if result is None:
            continue
        if result["verdict"] == "found":
            witness = result["witness"]
            print(f"{label}可达，最短 {len(witness['steps'])} 步")
            print_trace(report["model"]["places"], witness["steps"], witness["markings"])
        elif result["verdict"] == "absent":
            print(f"{label}不可达（已穷尽）")
        else:
            print(f"{label}未知（后继被截断）")


def read(path):
    return parse_json(Path(path).read_text(encoding="utf-8"))


def parser():
    base = argparse.ArgumentParser(prog="tokenreach", description="变迁可达簿 · 加权 Petri 网分析")
    commands = base.add_subparsers(dest="command", required=True)
    search = commands.add_parser("explore", help="生成可达图并查找最短见证")
    search.add_argument("model", type=Path)
    search.add_argument("--target", help='精确目标 JSON 对象，省略库所取零')
    search.add_argument("--max-states", type=int, default=10000, help="最多纳入的标识数，默认 10000")
    search.add_argument("--max-depth", type=int, help="最大触发深度，默认不限")
    search.add_argument("--json", type=Path, metavar="FILE", help="保存模型、查询、图和见证")
    search.add_argument("--dot", type=Path, metavar="FILE", help="保存 Graphviz DOT")
    basin = commands.add_parser("basin", help="判断哪些标识可能或必然死锁，打印路径与循环")
    basin.add_argument("model", type=Path)
    basin.add_argument("--at", type=int, default=0, help="选中标识的 BFS 编号，默认 0")
    basin.add_argument("--list", action="store_true", help="列出每个标识及区域分类")
    basin.add_argument("--max-states", type=int, default=10000)
    basin.add_argument("--max-depth", type=int)
    basin.add_argument("--json", type=Path, metavar="FILE", help="保存带分类和证明的区域报告")
    audit = commands.add_parser("check-basin", help="由原模型核对区域报告的状态图、分类和证明")
    audit.add_argument("report", type=Path)
    step = commands.add_parser("step", help="从初始标识执行变迁，查看下一步可选项")
    step.add_argument("model", type=Path)
    step.add_argument("steps", nargs="*")
    replay = commands.add_parser("replay", help="独立核对报告中的见证")
    replay.add_argument("report", type=Path)
    replay.add_argument("--kind", choices=["deadlock", "target"], default="deadlock")
    replay.add_argument("--shortest", action="store_true", help="独立排除更短见证")
    replay.add_argument("--max-states", type=int, help="最短性审计可纳入的标识数，默认 10000")
    restore = commands.add_parser("restore", help="向标准输出还原报告内的输入网")
    restore.add_argument("report", type=Path)
    return base


def show_basin(doc, show_all):
    names = {"escapable": "可避免死锁", "inevitable": "必然死锁",
             "safe": "死锁不可达", "unknown": "未知"}
    analysis = doc["analysis"]
    rows = analysis["states"]
    print(f"区域分析  ·  {len(rows)} 个标识  ·  {'完整图' if doc['complete'] else '截断图'}")
    for category, label in names.items():
        print(f"  {label}  {sum(row['class'] == category for row in rows)}")
    for node in doc["nodes"] if show_all else [doc["nodes"][doc["at"]]]:
        i = node["id"]
        print(f"#{i}  {format_marking(doc['model']['places'], node['marking'])}"
              f"  →  {names[rows[i]['class']]}")
    print(f"#{doc['at']} 的证据")
    deadpath = analysis["deadlock_path"]
    lasso = analysis["avoid_lasso"]
    for label, path in [("到达死锁", deadpath), ("进入循环", lasso and lasso["prefix"]),
                        ("可反复触发的循环", lasso and lasso["cycle"])]:
        if path is not None:
            print(f"  {label}  ·  {len(path['steps'])} 步")
            print_trace(doc["model"]["places"], path["steps"], path["markings"], "段起点")
    if deadpath is None and lasso is None:
        print("  已纳入的图中尚无死锁路径或循环见证")


def run(args):
    if args.command == "basin":
        if args.json is not None and args.model.resolve() == args.json.resolve():
            raise Invalid("输入网与区域报告需使用不同路径")
        net = Net.load(read(args.model))
        doc = build_basin(net, max_states=args.max_states, max_depth=args.max_depth, at=args.at)
        if args.json is not None:
            write(args.json, dumps(doc))
        show_basin(doc, args.list)
    elif args.command == "check-basin":
        check_basin(read(args.report))
        print("核对通过（标识图、截断边界、区域分类、死锁路径与循环证明）")
    elif args.command == "explore":
        paths = [p.resolve() for p in (args.model, args.json, args.dot) if p is not None]
        if len(paths) != len(set(paths)):
            raise Invalid("输入网、JSON 和 DOT 需使用不同路径")
        net = Net.load(read(args.model))
        target = None if args.target is None else parse_json(args.target)
        if args.target is not None and not isinstance(target, dict):
            raise Invalid("target 需要库所到整数的对象")
        report = explore(net, target=target, max_states=args.max_states, max_depth=args.max_depth)
        if args.json is not None:
            write(args.json, dumps(report))
        if args.dot is not None:
            write(args.dot, graphviz(report))
        summarize(report)
    elif args.command == "step":
        net = Net.load(read(args.model))
        markings, choices = simulate(net.data, args.steps)
        print_trace(net.places, args.steps, markings)
        print("下一步")
        if not choices:
            print("  模型没有变迁")
        for name, reason in choices.items():
            print(f"  {name}  {reason or '可触发'}")
    else:
        report = read(args.report)
        if not isinstance(report, dict) or report.get("format") != "tokenreach/1":
            raise Invalid("需要 tokenreach/1 报告")
        net = Net.load(report.get("model"))
        if args.command == "restore":
            print(dumps(net.data), end="")
            return
        result = report.get(args.kind)
        if not isinstance(result, dict) or result.get("verdict") != "found":
            raise Invalid("所选查询没有正见证可供重放")
        target = None
        if args.kind == "target":
            query = report.get("query")
            if not isinstance(query, dict):
                raise Invalid("缺少查询目标")
            target = net.marking(query.get("target"), "target")
        witness = result.get("witness")
        if args.shortest:
            budget = 10000 if args.max_states is None else args.max_states
            audit = certify(net.data, witness, args.kind, target, max_states=budget)
            verdict = audit["verdict"]
            if verdict == "shorter":
                shorter = audit["witness"]
                print(f"路径与终态合法；找到更短见证 {len(shorter['steps'])} 步")
                print_trace(net.places, shorter["steps"], shorter["markings"])
                return 2
            if verdict == "unknown":
                print(f"路径与终态合法；最短性未知（审计状态上限 {budget}）")
                return 3
            print(f"已证最短  ·  {len(witness['steps'])} 步")
        else:
            if args.max_states is not None:
                raise Invalid("--max-states 需与 --shortest 一起使用")
            verify(net.data, witness, args.kind, target)
            print(f"重放通过（路径与终态）  ·  {len(witness['steps'])} 步")
        print_trace(net.places, witness["steps"], witness["markings"])


def main():
    args = parser().parse_args()
    try:
        return run(args) or 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"输入或输出错误：{exc}", file=sys.stderr)
        return 2
