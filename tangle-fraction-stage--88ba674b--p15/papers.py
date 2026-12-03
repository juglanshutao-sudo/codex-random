"""Self-contained printable HTML worksheets. No JavaScript or network resources."""
from html import escape
from conway import move, show, representative
from drawing import Diagram, draw, STATIONS, ROPE
from cues import ACTION_DIAGRAMS, STOP_DIAGRAM


CSS = """
@page { size: A4; margin: 15mm 17mm; }
* { box-sizing: border-box }
body { max-width: 790px; margin: 28px auto; padding: 0 20px; color: #182c2b;
  font: 16px/1.55 "Noto Sans CJK SC", "Microsoft YaHei", sans-serif; background: white }
h1,h2,p { margin: 0 } h1 { font: 600 37px/1.25 "Noto Serif CJK SC",serif; margin: 8px 0 14px }
h2 { font-size: 21px; margin: 22px 0 8px }
p { margin-bottom: 10px } header { border-top: 5px solid #11555b; padding-top: 12px }
.rubric { font-size: 13px; font-weight: bold; letter-spacing: .08em; color:#11555b }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin: 12px 0 }
figure, .cue { margin: 0; border: 1px solid #bdcbc7; padding: 11px; break-inside: avoid }
figure svg { display: block; width: 100%; height: 220px }
figcaption { border-top: 1px solid #d9dfdc; padding-top: 6px; font-size: 13px }
footer { border-top: 1px solid #91a49b; margin-top: 18px; padding-top: 7px; font-size: 12px }
table { width:100%; border-collapse:collapse; font-size:14px; margin:10px 0 16px }
th,td { text-align:left; padding:5px 7px; border-bottom:1px solid #cbd6cf }
th { color:#11555b } thead { display:table-header-group } tr { break-inside:avoid }
.cue svg { display:block; width:100%; height:100px; margin:5px 0 }
.stop { display:flex; align-items:center; gap:15px; padding:6px 0 }
.stop svg { width:145px; flex-shrink:0 }
.cue strong { display:block; color:#11555b } .note { border-left: 3px solid #ae643a; padding-left:10px }
@media print { body { padding:0; margin:0; max-width:none; font-size:11pt }
 h1 { font-size: 27pt } h2 { font-size:15pt; break-after:avoid } figure svg { height:55mm }
 .sheet + .sheet { break-before: page } .two { gap:4mm } }
@media (max-width:530px) { body { margin:15px auto; padding:0 12px } h1 {font-size:28px}
 .two { grid-template-columns:1fr } table {font-size:12px} td,th {padding:4px 2px} }
"""
VIEW = "指挥站在南侧，面向北。从上方俯视，纸面上北下南、左西右东；“右侧”是场地东边。"
SETUP = ("从左上起逆时针标 A、B、C、D。A 与 D 持同一根绳，B 与 C 持另一根。"
         "站位 NW、NE、SE、SW 固定在地上，字母随人移动。")
CUES = ('<div class="two"><div class="cue"><strong>S · SWAP　右侧换位</strong>'
        '当前右上举绳跨过右下，两人互换位置。左侧两人原地持绳。</div>'
        '<div class="cue"><strong>R · ROTATE　全体转位</strong>'
        '连同两绳整体逆时针转 90°。右上到左上，左上到左下。全程握紧原绳端。</div></div>')
ENDING = "分数到达 0/1 后固定四个端点，轻轻拨开绳圈，整理成上下两条水平绳。"
NAMES = {"SWAP": "S · 换位", "ROTATE": "R · 转位"}


def header(label, title):
    return f'<header><div class="rubric">四人两绳　/　{label}</div><h1>{title}</h1></header>'


def document(title, pages):
    return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{escape(title)}</title><style>{CSS}</style><body>' +
            "".join(f'<section class="sheet">{s}</section>' for s in pages) + '</body></html>')


def table(headings, rows):
    return ("<table><thead><tr>" + "".join(f"<th>{s}</th>" for s in headings) +
            "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{s}</td>" for s in row) +
            "</tr>" for row in rows) + "</tbody></table>")


def blind_sheet(value, commands):
    pages = []
    per_page = 8
    spans = [commands[i:i+per_page] for i in range(0, len(commands), per_page)] or [[]]
    for j, block in enumerate(spans):
        out = header("指挥卡", "只看分数，指挥解缠")
        out += f'<p>把舞步历史交给另一组。本页起始分数 <b>{show(value)}</b>，从当前站位继续。</p>'
        out += f'<p>{VIEW}</p>' + ACTION_DIAGRAMS
        rows = []
        for k, command in enumerate(block, j*per_page+1):
            after = move(value, command)
            rows.append((k, show(value), NAMES[command], show(after)))
            value = after
        if rows:
            out += table(["步", "喊前", "口令", "喊后"], rows)
        if j == len(spans)-1:
            out += (f'<div class="stop">{STOP_DIAGRAM}<div><b>STOP · 固定四角</b><br>{ENDING}'
                    '沿上排绳从 NW 摸到 NE，再沿下排绳从 SW 摸到 SE，核对两条绳的终点。</div></div>')
        out += (f'<footer>正数或无穷时转位，负数时换位，零时停。'
                f'这张卡只根据起始分数生成。　{j+1} / {len(spans)}</footer>')
        pages.append(out)
    return pages


def plate(svg, caption):
    return f"<figure>{svg}<figcaption>{caption}</figcaption></figure>"


def replay_sheet(commands, hide=False):
    frames, pages = [], []
    diagram, value = Diagram(), (0, 1)
    for i, cmd in enumerate([None] + list(commands)):
        if cmd:
            diagram.apply(i, cmd)
            value = move(value, cmd)
        desc = "水平起步" if not cmd else NAMES[cmd]
        if cmd == "SWAP":
            cross = diagram.crossings[-1]
            desc += f"　{cross.over} 上跨 {cross.under}"
        fraction = "记录分数 ______" if hide else show(value)
        who = " / ".join(diagram.holders[s] for s in STATIONS)
        frames.append(plate(diagram.svg(), f"<b>{i:02d}　{desc}</b>　{fraction}<br>站位 NW / NE / SE / SW　{who}"))
    for i in range(0, len(frames), 4):
        out = header("持绳者图谱", "按图复演两绳舞步")
        out += f"<p>{VIEW}{SETUP}</p>" + CUES
        out += '<div class="two">' + "".join(frames[i:i+4]) + "</div>"
        out += (f'<footer>线条断口表示从下方通过。连续线在上。青色 AD，赭色 BC，'
                f'每个端点另标持绳者字母。　舞步图谱 {i//4+1} / {(len(frames)+3)//4}</footer>')
        pages.append(out)
    if not hide:
        final = header("教师核对页", f"终场分数　{show(value)}")
        ref = draw(representative(value))
        ref.match_holders(diagram.holders)
        final += '<div class="two">' + plate(diagram.svg(), f'本次原始投影 · {len(diagram.crossings)} 处交叉') + plate(
            ref.svg(), f'连分数标准代表 · {len(ref.crossings)} 处交叉') + "</div>"
        final += (f"<p>{VIEW}请按两图四角的同一组人名和绳色核对，左图是停下时的投影，"
                  "右图是保持这些绳端位置可以整理出的标准代表。</p>")
        if value == (0, 1):
            h = diagram.holders
            lines = []
            for side, left, right in [("上排","NW","NE"), ("下排","SW","SE")]:
                rope = "青绳" if ROPE[h[left]] == "AD" else "赭绳"
                lines.append(f"{side}{rope}从 {left}·{h[left]} 到 {right}·{h[right]}")
            final += f'<p class="note">{ENDING}{"，".join(lines)}。</p>'
        final += "<h2>核对交叉</h2>"
        rows = [(x.step, f"{x.over} 上跨 {x.under}") for x in diagram.crossings]
        final += table(["首次形成的步号", "当步持绳者"], rows) if rows else "<p>本轮没有换位。</p>"
        final += "<footer>交叉按首次形成的次序列出。后续全体转位会将已有交叉一同旋转。</footer>"
        pages.append(final)
    return pages
