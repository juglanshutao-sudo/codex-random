"""Offline standings, split sheets and printable appeal worksheets."""
import csv
import json
import tempfile
from html import escape
from pathlib import Path


def shown(value):
    return "—" if value is None else str(value)


def duration(seconds):
    if seconds is None:
        return "—"
    hours, rest = divmod(seconds,3600)
    minutes, sec = divmod(rest,60)
    return f"{hours}:{minutes:02}:{sec:02}"


def split_rows(runner):
    yield dict(kind="Start", sequence=0, code="START", state="OK" if runner["start"] is not None else "Untimed",
               raw_position=None, source_row=None, time=runner["start"], elapsed_s=0 if runner["start"] is not None else None, leg_s=None)
    for control in runner["controls"]:
        yield {"kind":"Control", **control}
    yield dict(kind="Finish",sequence=len(runner["controls"])+1,code="FINISH",
               state="OK" if runner["finish"] is not None else "Untimed",raw_position=None,source_row=None,
               time=runner["finish"],elapsed_s=runner["elapsed_s"],leg_s=runner["finish_leg_s"])


def card_text(r):
    lines = [f'#{r["bib"]}  {r["name"]}  /  {r["course"]}', f'{r["status"]}  ·  用时 {duration(r["elapsed_s"])}  ·  名次 {shown(r["rank"])}',
             f'最优对应数 {r["alignment_count"]}', "路线位  点号      原始位     时刻        单段        累计        来源             状态"]
    for cell in split_rows(r):
        source = f'punches.csv:{cell["source_row"]}' if cell["source_row"] is not None else "—"
        lines.append(f'{cell["sequence"]:>4}   {cell["code"]:<8} {shown(cell["raw_position"]):>4}    '
                     f'{duration(cell["time"]):>8}   {duration(cell["leg_s"]):>8}   {duration(cell["elapsed_s"]):>8}    {source:<15}  {cell["state"]}')
    for a in r["alternatives"]:
        positions = ", ".join(map(str, a["raw_positions"]))
        optional = "，也可能缺卡" if a["can_skip"] else ""
        lines.append(f'路线位 {a["sequence"]} 的最优对应候选：原始位 {positions}{optional}')
    for p in r["extras"]:
        lines.append(f'Additional   raw #{p["position"]}   {p["code"]}   {duration(p["time"])}   punches.csv:{p["source_row"]}')
    if r["issues"]:
        lines.append("复核项目  " + " / ".join(r["issues"]))
    if r["reason"]:
        lines.append("更正依据  " + r["reason"])
    return "\n".join(lines)


def html_table(headings, rows):
    header = "".join(f"<th>{escape(str(h))}</th>" for h in headings)
    body = []
    for row in rows:
        body.append("<tr>" + "".join("<td>" + escape(shown(cell)) + "</td>" for cell in row) + "</tr>")
    return "<table><thead><tr>" + header + "</tr></thead><tbody>" + "".join(body) + "</tbody></table>"


def appeal_html(records):
    forms = []
    print_pages = []
    for r in records:
        if not r["issues"]:
            continue
        pairs = {c["raw_position"]: c["sequence"] for c in r["controls"] if c["raw_position"] is not None}
        splits = html_table(("路线位","点号","原始位","时刻","单段","累计","判定"),
                            [(c["sequence"],c["code"],c["raw_position"],duration(c["time"]),duration(c["leg_s"]),duration(c["elapsed_s"]),c["state"]) for c in split_rows(r)])
        raw = html_table(("原始位","文件行","点号","卡内时刻","选定路线位"),
                         [(p["position"],p["source_row"],p["code"],duration(p["time"]),pairs.get(p["position"],"Additional")) for p in r["punches"]])
        alternatives = ""
        if r["alternatives"]:
            rows = [(a["sequence"], a["code"], ", ".join(map(str, a["raw_positions"])),
                     ", ".join(map(str, a["source_rows"])), "是" if a["can_skip"] else "否")
                    for a in r["alternatives"]]
            alternatives = "<h3>其他同样最优的对应</h3><p>每行列出该路线位的可能性，各行选择仍须共同保持顺序。</p>" + html_table(
                ("路线位", "点号", "可用原始位", "对应文件行", "可缺卡"), rows)
        correction = ""
        if r["reason"]:
            correction = "<p>登记赛道 " + escape(r["registered_course"]) + " · 更正依据 " + escape(r["reason"]) + "</p>"
        issues = "".join("<li>" + escape(note) + "</li>" for note in r["issues"])
        page_id = f"runner_{len(forms) + 1}"
        identity = f'#{r["bib"]}  {r["name"]}  /  {r["course"]}'
        # Escape each character for CSS strings, including user-supplied punctuation.
        css_identity = "".join(f"\\{ord(ch):x} " for ch in identity)
        print_pages.append(f'@page {page_id} {{ margin: 16mm 12mm; @top-left {{ content: "{css_identity}"; }} }}')
        forms.append(f"""<article style="page:{page_id}"><header><div><small>定向越野 · 计时台</small>
<h2>#{escape(r['bib'])}　{escape(r['name'])}</h2></div><strong>{escape(r['status'])}</strong></header>
<p>{escape(r['course'])}　用时 {duration(r['elapsed_s'])}　名次 {shown(r['rank'])}　最优对应 {r['alignment_count']} 种</p>
{correction}<ul>{issues}</ul><h3>路线和分段</h3>{splits}{alternatives}<h3>原始指卡顺序</h3>{raw}
<p class="rule">对应规则：先最大化有序匹配点数，再取最早的路线位置及原始位置。— 表示无可用数值。</p>
<div class="sign"><b>{escape(identity)}</b><br>复核结论 __________________________　经办人 __________　日期 __________</div></article>""")
    intro = f'<h1>指卡复核纸</h1><p>共 {len(records)} 名选手，{len(forms)} 张待核记录。文件行指向 punches.csv。</p>'
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>指卡复核纸</title><style>
*{box-sizing:border-box}body{margin:24px auto;padding:0 16px;max-width:900px;background:#f3f3ed;color:#152422;font:15px/1.5 system-ui,sans-serif}
article{background:white;margin:20px 0;padding:26px;border:1px solid #c5cdc8}
header{display:flex;align-items:center;justify-content:space-between;border-bottom:3px solid #254841}
h1,h2,h3{line-height:1.2}small,strong,h3{color:#244e45}h3{margin-bottom:8px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{padding:4px;text-align:left;border-bottom:1px solid #d2d9d6}
th{background:#e7eee8}.rule{font-size:.85em}.sign{margin-top:25px;border-top:1px solid #647b73;padding-top:18px}
@media print{@page{margin:12mm}body{padding:0;margin:0;max-width:none;background:white;font-size:10pt}body>h1,body>p{display:none}article{border:0;margin:0;padding:0;break-before:page}article:first-of-type{break-before:auto}tr{break-inside:avoid}h3{break-after:avoid}.sign{break-inside:avoid}}
""" + "\n".join(print_pages) + "</style><body>" + intro + "".join(forms) + "</body></html>"


def write_csv(path, fields, records):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def export(records, target):
    if target.exists():
        raise ValueError(f"{target}: output already exists; choose a new report directory")
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        stage = Path(temp)/"reports"
        stage.mkdir()
        eligible = sorted((r for r in records if r["rank"] is not None),
                          key=lambda r:(r["course"],r["rank"],r["bib"]))
        write_csv(stage/"standings.csv",["course","rank","bib","name","elapsed_s"],eligible)
        split_fields = ["bib","course","kind","sequence","code","state","raw_position","source_row","time","elapsed_s","leg_s"]
        write_csv(stage/"splits.csv",split_fields,({"bib":r["bib"],"course":r["course"],**s}
                                                   for r in records for s in split_rows(r)))
        (stage/"audit.json").write_text(json.dumps({"schema":1,"runners":records},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        (stage/"appeals.html").write_text(appeal_html(records),encoding="utf8")
        stage.rename(target)
