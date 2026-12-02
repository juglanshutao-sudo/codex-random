"""Create and reopen a local TTML extraction bundle."""
import argparse
import html
import json
import os
from pathlib import Path
import sys
import tempfile

from timing import InputError, LIMIT, resolve

STATUS = {"exported": "已导出", "outside": "超出上界", "zero": "空区间", "below-ms": "不足毫秒精度"}


def stamp(ms):
    hours, part = divmod(ms, 3600000)
    minutes, part = divmod(part, 60000)
    seconds, ms = divmod(part, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{ms:03d}"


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


def describe(path, node):
    attrs = " ".join(f"{k}={v}" for k, v in node["attrs"].items()) or "无显式时间"
    ident = f' #{node["xml_id"]}' if node["xml_id"] else ""
    ends = "，".join(f"{k}→{v}s" for k, v in node["candidates_s"].items())
    return (f'{path}{ident} [{node["mode"]}] {attrs}\n'
            f'  原点 {node["anchor"]} @ {node["anchor_s"]}s → 开始 {node["start_s"]}s\n'
            f'  终点 {node["end_s"]}s ← {node["end_source"]}' + (f' ({ends})' if ends else ""))


def explain(report, cue):
    lines = [f'{cue["id"]}  {cue["text"]}', f'{cue["start_s"]}s → {cue["end_s"]}s  {STATUS[cue["status"]]}']
    lines.extend(describe(p, n) for p, n in lineage(report, cue["path"]))
    return "\n".join(lines)


def page(report):
    esc = html.escape
    items = []
    for cue in report["cues"]:
        chain = (esc(describe(p, n)) for p, n in lineage(report, cue["path"]))
        items.append('<details id="' + cue["id"] + '"><summary><code>' + cue["id"] + '</code>'
            + '<span>' + esc(cue["text"]) + '</span><small>' + stamp(cue["start_ms"]) + ' → '
            + stamp(cue["end_ms"]) + ' · ' + STATUS[cue["status"]] + '</small></summary><pre>'
            + '\n\n'.join(chain) + '</pre></details>')
    return '''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>字幕时间谱</title><style>
*{box-sizing:border-box}body{margin:0;background:#f5f4ed;color:#192f31;font:16px/1.6 system-ui,sans-serif}
main{max-width:1000px;margin:auto;padding:clamp(20px,6vw,76px) 5vw}
h1{font-size:clamp(34px,5vw,64px);line-height:1.1;letter-spacing:-.04em;margin:.25em 0}
header{border-top:5px solid #1c7062;padding:16px 0 28px}h2{font-size:18px}a{color:#185f53}
details{margin:10px 0;background:#fff;border:1px solid #c8d1ca;border-radius:4px}
summary{cursor:pointer;padding:15px}summary span{white-space:pre-line;font-weight:600}
code{color:#1c6659;margin-right:14px}small{display:block;margin-left:25px;color:#465b57}
pre{margin:0;padding:18px;font:14px/1.65 monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#ecf1eb}
</style><main><header><div>CUE ANCESTRY</div><h1>字幕时间谱</h1><div>''' + esc(report["source"]) + ' · ' + str(len(items)) + ''' 个文本段</div></header>
<nav><a href="subtitles.vtt" download>下载 WebVTT</a>　<a href="trace.json" download>下载精确时间清单</a></nav>
<h2>选择字幕，展开时间来源</h2>''' + "".join(items) + '</main></html>\n'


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
    read = cmds.add_parser("inspect", help="重开 trace.json 并打印指定字幕的来源")
    read.add_argument("bundle", type=Path)
    read.add_argument("cue", help="C0001 等清单编号；可在 index.html 查看")
    args = parser.parse_args()
    try:
        if args.command == "export":
            report = export(args.input, args.output)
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
