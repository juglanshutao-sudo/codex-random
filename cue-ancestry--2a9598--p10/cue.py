"""Create and reopen a local TTML extraction bundle."""
import argparse
import html
import json
import os
from pathlib import Path
import sys
import tempfile

from fractions import Fraction

from timing import InputError, LIMIT, nearest_ms, resolve

from report import STATUS, page, stamp


def vtt(report):
    blocks = ["WEBVTT\n"]
    for cue in sorted(report["cues"], key=lambda c: c["start_ms"]):
        if cue["status"] == "exported":
            blocks.append(f'{cue["id"]}\n{stamp(cue["start_ms"])} --> {stamp(cue["end_ms"])}\n'
                          + html.escape(cue["text"], quote=False) + "\n")
    return "\n".join(blocks)


def lineage(report, path):
    chain = []
    seen = set()
    while path is not None:
        if path in seen:
            raise InputError("清单父链出现循环")
        seen.add(path)
        node = report["nodes"][path]
        chain.append((path, node))
        path = node["parent"]
    return reversed(chain)


def both(value):
    return f'{value}s ({stamp(nearest_ms(Fraction(value)))})'


def describe(path, node):
    attrs = " ".join(f"{k}={v}" for k, v in node["attrs"].items()) or "无显式时间"
    ident = f' #{node["xml_id"]}' if node["xml_id"] else ""
    ends = "，".join(f"{k}→{both(v)}" for k, v in node["candidates_s"].items())
    return (f'{path}{ident} [{node["mode"]}] {attrs}\n'
            f'  原点 {node["anchor"]} @ {both(node["anchor_s"])} → 开始 {both(node["start_s"])}\n'
            f'  终点 {both(node["end_s"])} ← {node["end_source"]}' + (f' ({ends})' if ends else ""))


def explain(report, cue):
    lines = [f'{cue["id"]}  {cue["text"]}', f'{cue["start_s"]}s → {cue["end_s"]}s  {STATUS[cue["status"]]}']
    ancestors = list(lineage(report, cue["path"]))
    lines.extend(describe(p, n) for p, n in ancestors)
    # Follow end dependencies off the structural ancestor chain. Use a visited
    # set because parallel branches may share a clipping ancestor.
    seen = {p for p, _ in ancestors}
    pending = []
    for path, node in ancestors:
        if node["anchor"].endswith(":end"):
            pending.append(("顺序前驱", node["anchor"].rsplit(":", 1)[0]))
    while pending:
        relation, path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        node = report["nodes"][path]
        lines.append(relation + " · " + describe(path, node))
        if node["end_source"] == "children":
            children = node.get("end_children")
            if children is None:  # Bundles produced by V1 carry only parent paths.
                children = [p for p, child in report["nodes"].items()
                            if child["parent"] == path and child["end_s"] == node["end_s"]]
                if node["mode"] == "seq":
                    children = children[-1:]
            pending.extend(("决定组终点的子项", p) for p in reversed(children))
        elif node["end_source"] in report["nodes"]:
            pending.append(("终点约束", node["end_source"]))
    return "\n".join(lines)


def export(source, target):
    if target.exists() or target.is_symlink():
        raise InputError(f"输出目录已存在，请指定新目录 {target}")
    with source.open("rb") as stream:
        report = resolve(stream.read(LIMIT + 1), source.name)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as staging:
        bundle = Path(staging) / "bundle"
        bundle.mkdir()
        contents = {"trace.json": json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                    "subtitles.vtt": vtt(report), "index.html": page(report)}
        for name, body in contents.items():
            (bundle / name).write_text(body, encoding="utf-8")
        os.rename(bundle, target)
    return report


def main():
    parser = argparse.ArgumentParser(description="导出 TTML 有效时间与来源，或重开已有清单")
    cmds = parser.add_subparsers(dest="command", required=True)
    build = cmds.add_parser("export", help="把 TTML 展开到新目录")
    build.add_argument("input", type=Path)
    build.add_argument("output", type=Path)
    demo = cmds.add_parser("demo", help="用录音棚样例生成可离线打开的追踪报告")
    demo.add_argument("output", type=Path, help="新目录")
    read = cmds.add_parser("inspect", help="重开 trace.json 并打印指定字幕的来源")
    read.add_argument("bundle", type=Path)
    read.add_argument("cue", help="C0001 等清单编号；可在 index.html 查看")
    args = parser.parse_args()
    try:
        if args.command in ("export", "demo"):
            source = args.input if args.command == "export" else Path(__file__).with_name("examples") / "studio.ttml"
            report = export(source, args.output)
            count = sum(c["status"] == "exported" for c in report["cues"])
            print(f'已导出 {count}/{len(report["cues"])} 段 · {args.output / "index.html"}')
        else:
            report = json.loads((args.bundle / "trace.json").read_text(encoding="utf-8"))
            if not isinstance(report, dict) or report.get("format") != "cue-ancestry/1":
                raise InputError("清单格式不受支持")
            found = next((c for c in report["cues"] if c["id"] == args.cue), None)
            if found is None:
                raise InputError("未找到字幕编号 " + args.cue)
            print(explain(report, found))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"错误 · {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
