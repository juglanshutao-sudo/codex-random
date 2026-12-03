"""Printable field sheet with a self-contained interactive team index."""
import base64
from html import escape
import json
from pathlib import Path
from collections import Counter

HERE = Path(__file__).resolve().parent
LABEL = {"difference":"有差异","match":"相符","baseline":"基准","incomplete":"不可比较"}

def h(x):
    return escape(str(x), quote=True)

def j(text):
    return json.dumps(text,ensure_ascii=False,sort_keys=True,indent=2).replace("<","\\u003c")

def loc(hits):
    return "、".join(f'{p["leg"]}.{p["order"]} {h(p["course"])} · 区间 {p["segment"]}' for p in hits) or "无"

def peer_groups(teams):
    """Compare complete assignments by their directed traversals, including multiplicity."""
    grouped={}
    for team in teams:
        if team["status"]=="incomplete" or team.get("reasons"):
            continue
        counts=Counter()
        for assignment in team["maps"]:
            route=assignment["route"]
            counts.update(zip(route,route[1:]))
        signature=tuple(sorted(counts.items()))
        grouped.setdefault(signature,[]).append(team["key"])
    return sorted(grouped.values(),key=lambda members:(-len(members),members))


def report(d,live_raw=None):
    teams=[t for g in d["groups"] for t in g["teams"]]
    count=Counter(t["status"] for t in teams)
    first=next((t["key"] for t in teams if t["status"] in ("difference","incomplete")),teams[0]["key"])
    options = "".join(f'<option value="{t["key"]}">{h(t["bib"] or t["name"])} · {t["key"]} · {LABEL[t["status"]]}</option>' for t in teams)
    nav=[]
    cards=[]
    for gi,g in enumerate(d["groups"],1):
        nav.append(f'<h3>第 {g["race"]} 阶段 · {h(g["class"] or "班组待确认")}</h3><p>{h(" / ".join(g["families"]) or "无路线族")} · {len(g["teams"])} 队</p>')
        classes=peer_groups(g["teams"])
        groups_text="；".join(f"{len(members)} 队（{h('、'.join(members))}）" for members in classes)
        nav.append(f'<p class="peer-groups">相同赛段组成：{groups_text or "无完整分派"}。支持数仅供取图核查。</p>')
        for t in g["teams"]:
            key=t["key"]
            status=t["status"]
            nav.append(f'<button type="button" data-team="{key}"><b>#{h(t["bib"] or "—")} {h(t["name"] if t["name"]!=t["bib"] else "")}</b><span class="{status}">{LABEL[status]}</span></button>')
            diffs=[]
            for e in t["differences"]:
                delta=e["delta"]
                diffs.append(f'<tr><th>{h(e["from"])} → {h(e["to"])}</th><td>{e["expected"]} / {e["actual"]}</td><td class="{"extra" if delta>0 else "lack"}">{"余" if delta>0 else "缺"} {abs(delta)}</td></tr><tr class="hits"><td colspan="3">基准　{loc(e["reference_hits"])}<br>本队　{loc(e["team_hits"])}</td></tr>')
            maps="".join(f'<tr><th>{m["leg"]}.{m["order"]}</th><td><strong>{h(m["course"] or "未指定")}</strong><small>{h(m["family"])}</small></td><td>{h(" → ".join(m["route"]) or "未解析")}</td></tr>' for m in t["maps"])
            causes="".join(f'<li>{h(s)}</li>' for s in t["reasons"])
            note=("此队提供本组比较基准。" if status=="baseline" else "与基准队的有向赛段及次数逐项相符。") if not causes else ""
            differences=('<table><thead><tr><th>有向赛段</th><th>基准 / 本队</th><th>次数差</th></tr></thead><tbody>'+"".join(diffs)+'</tbody></table><p class="muted">同一边可能出现在多张图上。下列位置供追查，最终责任图须与配图计划核对。</p>' if diffs else f'<p>{note}</p>')
            cards.append(f'''<article id="{key}" data-status="{status}"><div class="folio">分图核对单 / {key}</div><div class="headline"><h2>#{h(t["bib"] or "—")}　{h(t["name"] if t["name"]!=t["bib"] else "队")}</h2><b class="stamp {status}">{LABEL[status]}</b></div>
            <p>第 {g["race"]} 阶段（XML raceNumber {h(d["races"][g["race"]-1]["number"] or "未填")}） · {h(g["class"] or "班组待确认")} · 对照 {g["base"]} · {t["segments"]} 次赛段</p><h3>赛段差异</h3><ul>{causes}</ul>{differences}<h3>逐棒配图</h3><table><thead><tr><th>棒.序</th><th>路线 / 族</th><th>有序控制点</th></tr></thead><tbody>{maps}</tbody></table></article>''')
    css=(HERE/"report.css").read_text()
    js=(HERE/"reader.js").read_text()
    setup=""
    if live_raw is not None:
        setup=f'''<details class="setup"><summary>导入 XML 或调整可比组</summary><form action="/audit" method="post" enctype="multipart/form-data">
        <input type="hidden" name="prior_selected" value="{h(",".join(d["selection"]))}"><input type="hidden" name="prior_reference" value="{h(d["reference"] or "")}">
        <input type="hidden" name="source" value="{base64.b64encode(live_raw).decode()}"><label>替换 CourseData 文件 <input type="file" name="xml" accept=".xml"></label>
        <label>指定分派记录（逗号分隔；空白使用自动组）<input name="selected" value="{h(",".join(d["selection"]))}" placeholder="R1T1,R1T2"></label>
        <label>基准记录（留空自动）<input name="reference" value="{h(d["reference"] or "")}" placeholder="R1T1"></label><button>重新核对</button></form></details>'''
    return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><link rel="icon" href="data:,"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(d["event"])} · 分图校样</title><style>{css}</style>
    <header><b>◩　接力分图校样</b><span>赛前技术监督 · CourseData 3.0</span></header><main>
    <div class="top"><div><div class="folio">比赛 / 分图记录</div><h1>{h(d["event"] or "未命名比赛")}</h1><p>对照每队合计的有向赛段，追回配图差异。</p></div>
    <div class="actions"><button id="save">保存证书</button><button id="print">打印当前队</button></div></div>{setup}
    <div class="metrics"><div><b>{len(teams)}</b>参核队次</div><div><b>{len(d["groups"])}</b>可比组</div><div><b>{count["difference"]}</b>差异队次</div><div><b>{count["incomplete"]}</b>不可比较</div></div>
    <div class="layout"><aside><label for="picker">选择分图记录</label><select id="picker">{options}</select><nav>{"".join(nav)}</nav></aside><section>{"".join(cards)}</section></div>
    <footer>结论限于所选分派与基准的相对一致性。自动组按阶段、已填班组、路线族集合和并行人数建立，班组缺失时须由监督确认。<br>输入 SHA-256 <code>{d["sha256"]}</code></footer></main>
    <script id="proof" type="application/json">{j(d)}</script><script>const initial="{first}";{js}</script></html>'''
