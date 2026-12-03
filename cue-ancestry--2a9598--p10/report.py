"""Build an offline, linked inspector for the resolved TTML document."""
from fractions import Fraction
from html import escape
from pathlib import Path

from timing import nearest_ms

STATUS = {"exported": "已导出", "outside": "超出上界", "zero": "空区间", "below-ms": "不足毫秒精度"}
TEMPLATE = Path(__file__).with_name("report.html")


def stamp(ms):
    hours, part = divmod(ms, 3600000)
    minutes, part = divmod(part, 60000)
    seconds, ms = divmod(part, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{ms:03d}"


def time_pair(value):
    clock = stamp(nearest_ms(Fraction(value)))
    return f'<span class="time"><b>{clock}</b><small>{escape(value)} s</small></span>'


def page(report):
    nodes = report["nodes"]
    cues = {c["path"]: c for c in report["cues"]}
    ids = {path: cues[path]["id"] if path in cues else f"N{i:04d}"
           for i, path in enumerate(nodes, 1)}

    def label(path):
        if path in cues:
            return cues[path]["id"] + " · " + cues[path]["text"].replace("\n", " ")
        node = nodes[path]
        return (node["role"] + " #" + node["xml_id"] if node["xml_id"]
                else path.rsplit("/", 1)[1])

    def link(path, relation):
        return (f'<a class="jump" href="#{ids[path]}"><small>{relation}</small>'
                f'<span>{escape(label(path))}</span><i aria-hidden="true">↗</i></a>')

    def panel(path, node):
        cue = cues.get(path)
        anchor = node["anchor"]
        if anchor == "media:0":
            origin = '<span class="source">媒体时间零点</span>'
        else:
            source, edge = anchor.rsplit(":", 1)
            origin = link(source, "顺序前驱 · 终点" if edge == "end" else "父容器 · 起点")
        origin += time_pair(node["anchor_s"])
        attrs = node["attrs"]
        start = (f'<div class="line"><span>原点</span><div>{origin}</div></div>'
                 f'<div class="line"><span>开始偏移</span><code>{escape(attrs.get("begin", "0s"))}</code></div>')
        candidate_lines = []
        for key, value in node["candidates_s"].items():
            rule = f'{key}={attrs[key]}'
            losing = Fraction(value) > Fraction(node["end_s"])
            tag = '<em>晚于有效终点</em>' if losing else ''
            candidate_lines.append(f'<div class="line"><span>候选终点</span><div><code>{escape(rule)}</code>{tag}'
                                   + time_pair(value) + '</div></div>')
        end_source = node["end_source"]
        if end_source == path:
            winning = " / ".join(k for k, v in node["candidates_s"].items() if v == node["end_s"])
            source = f'<span class="source">本节点的 {escape(winning)}</span>'
        elif end_source == "children":
            source = "".join(link(child, "决定组终点的子项") for child in node["end_children"])
        elif end_source == "empty":
            source = '<span class="source">空内容 · 结束于起点</span>'
        else:
            source = link(end_source, "祖先上界 · 终点")
        end = "".join(candidate_lines) + f'<div class="line"><span>决定来源</span><div>{source}</div></div>'
        heading = cue["text"] if cue else label(path)
        status = STATUS[cue["status"]] if cue else ("顺序容器" if node["mode"] == "seq" else "并行容器")
        flags = ' class="problem"' if cue and cue["status"] != "exported" else ''
        if cue and cue["status"] == "outside":
            end_title = "可用上界"
        else:
            end_title = "有效终点"
        attributes = ' '.join(f'{k}="{v}"' for k, v in attrs.items()) or '无显式时间属性'
        return (f'<article id="{ids[path]}" tabindex="-1" class="panel"><div class="meta"><code>{ids[path]}</code>'
                f'<span{flags}>{status}</span><a class="list-back" href="#cue-list">返回字幕目录 ↑</a></div>'
                f'<h2>{escape(heading)}</h2><div class="bounds">'
                f'<div><h3>开始时间</h3>{time_pair(node["start_s"])}</div>'
                f'<div><h3>{end_title}</h3>{time_pair(node["end_s"])}</div></div>'
                f'<section><h3>起点来源</h3>{start}</section>'
                f'<section><h3>终点来源</h3>{end}</section>'
                f'<footer><small>XML 路径</small><code>{escape(path)}</code><code>{escape(attributes)}</code></footer></article>')

    items = []
    for cue in cues.values():
        code = cue["id"]
        state = '' if cue["status"] == "exported" else f'<em>{STATUS[cue["status"]]}</em>'
        items.append(f'<li><a href="#{code}"><span class="row-id">{code}</span><span class="row-text">'
                     + escape(cue["text"].replace("\n", " ")) + '</span><small>'
                     + stamp(cue["start_ms"]) + ' → ' + stamp(cue["end_ms"]) + '</small>' + state + '</a></li>')
    all_panels = "".join(panel(p, n) for p, n in nodes.items())
    exported = sum(c["status"] == "exported" for c in cues.values())
    empty = '<p>文档没有包含文字的段落。</p>' if not items else ''
    main = (f'<header><div class="mast"><h1>字幕时间谱</h1><div><span>{escape(report["source"])}</span>'
            f'<small>{exported} / {len(items)} 段已导出</small></div></div>'
            '<nav aria-label="导出文件"><a href="subtitles.vtt" download>下载 WebVTT ↓</a>'
            '<a href="trace.json" download>精确时间清单 ↓</a></nav></header>'
            f'<main><aside id="cue-list" tabindex="-1"><h2>字幕目录</h2><ul>{"".join(items)}</ul>{empty}</aside>'
            f'<div id="inspector">{all_panels}</div></main>')
    default_id = next(iter(cues.values()))["id"] if cues else next(iter(ids.values()))
    # All source content is escaped above; static template substitution is one-way.
    return TEMPLATE.read_text(encoding="utf-8").replace("__DEFAULT__", default_id).replace("<!--REPORT-->", main)
