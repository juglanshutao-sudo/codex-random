"""Standalone print pages. The panel renderer accepts only public card IDs and codes."""
import csv
from dataclasses import dataclass
from html import escape
import io
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED
from method import ORDERS
from session import new_file

STYLE = """
* {box-sizing:border-box} body{margin:0;background:#e9ede9;color:#162e2c;font:16px/1.52 "Noto Sans CJK SC","Microsoft YaHei",sans-serif}
main{max-width:900px;margin:2rem auto;background:white;padding:30px} h1,h2,p{margin:.3em 0}
.meta, small {font-size:12px;letter-spacing:.06em} .sheet,.ticket,tr{break-inside:avoid}
.sheet+.sheet{break-before:page}.ticket{border:1px solid #425d57;padding:22px;margin-bottom:15px}
.head{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #304e46;padding-bottom:8px}
.head b,td,code,.num{font-variant-numeric:tabular-nums}.num{font:700 32px/1.3 monospace;letter-spacing:.06em}
ol{list-style:none;display:flex;padding:0;margin:14px 0;gap:12px}li{flex:1;padding:12px 8px;text-align:center;border:1px solid #737e79}
li small{display:block;margin-bottom:4px}.circle{display:inline-block;width:.58em;height:.58em;border:2px solid;border-radius:50%;vertical-align:middle}
table{border-collapse:collapse;width:100%;font-size:14px;margin:16px 0}th,td{padding:6px;border-bottom:1px solid #a0afa9;text-align:left}
th{background:#e5ece8}td{vertical-align:top}.key{border-left:5px solid #744d21;padding:10px 14px;background:#f8f3e9}.key strong{overflow-wrap:anywhere}
@page{size:A4;margin:12mm}@media print{body,main{margin:0;background:white} main{width:100%;padding:0;max-width:none}.ticket{padding:8mm;margin-bottom:8mm}th{background:none}thead{display:table-header-group}}
"""


def page(title, body):
    return f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title><style>{STYLE}</style><main>{body}</main></html>\n'


@dataclass(frozen=True)
class Card:
    id: str
    codes: tuple


def blind_cards(cards):
    tickets=[]
    for c in cards:
        choices="".join(f'<li><small>{position}</small><span class="num"><span class="circle"></span> {code}</span></li>'
                        for position,code in zip(("左杯","中杯","右杯"),c.codes))
        tickets.append(f'<article class="ticket"><div class="head"><b>三杯盲评</b><small>评审卡 · {c.id}</small></div>'
                       '<h2>哪一杯与另外两杯不同？</h2><p>从左到右按次序品评。两杯相同，一杯不同。即使不确定，也请独立选一杯。</p>'
                       f'<ol>{choices}</ol><p>在所选盲码旁的圆圈内打勾。将此卡交回工作人员。</p></article>')
    return page("三杯盲评 · 评审卡","".join('<section class="sheet">'+"".join(tickets[i:i+2])+'</section>' for i in range(0,len(tickets),2)))


def cup_labels(cards):
    """Nine tray rows per A4 sheet. All detachable pieces are safe on a blind cup."""
    style = """<style>
    .label-sheet{break-inside:avoid;margin-bottom:2rem}.label-sheet+.label-sheet{break-before:page}
    .label-row{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px dashed #566963}
    .label-row:last-child{border-bottom:1px dashed #566963}
    .cup{height:23mm;border-left:1px dashed #566963;display:flex;flex-direction:column;align-items:center;justify-content:center}
    .cup:last-child{border-right:1px dashed #566963}.cup small{font:12px monospace;letter-spacing:.06em}.cup b{font-size:26px;line-height:1.3}
    @media print{.label-sheet{margin:0}.label-sheet p{font-size:12px}}
    </style>"""
    sheets = []
    for i in range(0,len(cards),9):
        group = cards[i:i+9]
        header = f'<div class="head"><h2>三杯盲评 · 杯签</h2><small>第 {i//9+1} / {(len(cards)+8)//9} 页</small></div>'
        rows = []
        for c in group:
            pieces = ''.join(f'<div class="cup"><small>{c.id}</small><b>{pos} {code}</b></div>'
                             for pos,code in zip("左中右",c.codes))
            rows.append(f'<div class="label-row">{pieces}</div>')
        sheets.append('<section class="label-sheet">'+header+
                      '<p>沿虚线剪开，每杯一签。贴杯后，按同一盘卡号和左、中、右杯位逐一复核。</p>'+
                      ''.join(rows)+'</section>')
    return page("三杯盲评 · 杯签",style+''.join(sheets))


def csv_text(header, rows):
    f=io.StringIO(newline="")
    w=csv.writer(f,lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return f.getvalue()


def preparation(plan):
    trays, samples = plan["trays"], plan["samples"]
    stats=" · ".join(f"{o} × {sum(t['order']==o for t in trays)}" for o in ORDERS)
    totals = {letter:sum(t["order"].count(letter) for t in trays) for letter in "AB"}
    head=f'<div class="head"><h1>厨房备样单</h1><b>仅工作人员 · {plan["id"]}</b></div>'
    key='<div class="key">'+''.join(f'<div><b>{s}</b>　<strong>{escape(samples[s])}</strong>　{totals[s]} 杯</div>' for s in "AB")+'</div>'
    rows=[]
    for t in trays:
        cells="".join(f'<td><b>{code}</b>　{letter}</td>' for code,letter in zip(t["codes"],t["order"]))
        rows.append(f'<tr><td>{t["card"]}</td>{cells}<td>□</td></tr>')
    repeated = '<tr><th colspan="5">'+head+key+'</th></tr>'
    return page("三杯盲评 · 厨房专用",'<p>按同一行从左至右摆盘，盲码朝向评审。核对后仅交出该盘与对应评审卡。</p>'+
                f'<p class="meta">{len(trays)} 盘　·　预登记 α = {plan["alpha"]}</p><p class="meta">{stats}</p>'+
                '<table><thead>'+repeated+'<tr><th>卡号</th><th>左　码 / 样</th><th>中　码 / 样</th><th>右　码 / 样</th><th>复核</th></tr></thead><tbody>'+
                "".join(rows)+'</tbody></table>')


def print_files(plan):
    cards=[Card(t["card"],tuple(t["codes"])) for t in plan["trays"]]
    output = {"panel/all-cards.html":blind_cards(cards), "staff/preparation.html":preparation(plan),
              "staff/cup-labels.html":cup_labels(cards),
              "staff/responses-template.csv":csv_text(("card","choice","status","reason"),((c.id,"","","") for c in cards)),
              "staff/preparation.csv":csv_text(("card","order","code1","code2","code3"),
                                               ((t["card"],t["order"],*t["codes"]) for t in plan["trays"]))}
    for c in cards:
        output[f"panel/{c.id}.html"]=blind_cards([c])
    return output


def export_print(path, plan):
    path = Path(path)
    path.mkdir(mode=0o700)
    try:
        for relative, content in print_files(plan).items():
            file = path/relative
            file.parent.mkdir(exist_ok=True)
            file.write_text(content,encoding="utf-8")
    except BaseException:
        shutil.rmtree(path)
        raise


def report_text(report):
    r=report
    lines=["三杯盲评 · 封存报告",f'场次 {r["session"]}　封存 {r["sealed"]}',
           f'样品 A　{r["samples"]["A"]}　样品 B　{r["samples"]["B"]}',
           f'应邀 {r["invited"]}　交回 {r["returned"]}（有效 {r["valid"]}、已回无效 {r["invalid"]}）　确认缺席 {r["absent"]}　未收回 {r["missing"]}　答对 {r["correct"]}',
           f'独立单次三角差异检验。机会答对率 1/3，预登记 α = {r["alpha"]}。']
    if r["valid"]:
        k=r["critical_correct"]
        lines += [f'单侧精确 P(X ≥ {r["correct"]}) = {r["p_exact"]} ≈ {r["p_value"]:.8g}。',
                  f'按 {r["valid"]} 份有效回答，达到门槛至少需 {k} 人答对。' if k else '以本次有效人数，即使全部答对也无法达到预登记门槛。']
    lines.append({"difference":"本场有统计证据支持两批样品存在可感知差异。",
                  "insufficient":"本场对可感知差异的证据不足。相同性或等效性仍需专门设计验证。",
                  "no_data":"没有有效回答，本场无法检验可感知差异。"}[r["decision"]])
    lines += ["每位评审独立作答一次。此检验无法确定差异属性、大小或偏好；缺答可能影响代表性。",
              f'回收文件 SHA-256　{r["input_sha256"]}']
    return "\n".join(lines)+"\n"


def archive(path, closed_session):
    plan,raw,report,ledger = closed_session
    manifest = {"format":1,"visibility":"staff-only","session":plan["id"],
                "description":"工作人员档案；包括原始交卷、制备键、盲卡及封存统计。"}
    files = print_files(plan)
    files.update({"manifest.json":json.dumps(manifest,ensure_ascii=False,indent=2),
                  "session/plan.json":json.dumps(plan,ensure_ascii=False,indent=2),
                  "input/original.csv":raw, "results/report.txt":report_text(report),
                  "results/report.json":json.dumps(report,ensure_ascii=False,indent=2),
                  "results/ledger.csv":csv_text(("card","order","odd_code","choice","outcome","reason"),ledger)})
    with new_file(path) as temp, ZipFile(temp,"w",ZIP_DEFLATED) as z:
        for name,data in files.items():
            z.writestr(name,data)
