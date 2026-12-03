from html import escape
import xml.etree.ElementTree as ET


def marked_xml(original, prefix, breaks):
    bars = original.find(prefix+'part').findall(prefix+'measure')
    for index, bar in enumerate(bars):
        for mark in bar.findall(prefix+'print'):
            for key in ('new-page', 'blank-page', 'page-number'):
                mark.attrib.pop(key, None)
        if index in breaks:
            if len(bar) and bar[0].tag == prefix+'print':
                mark = bar[0]
            else:
                mark = ET.Element(prefix+'print')
                bar.insert(0, mark)
            mark.set('new-page', 'yes')
            mark.set('new-system', 'yes')
    return ET.tostring(original, encoding='utf-8', xml_declaration=True)


CSS = """
:root{font-family:Inter,'Noto Sans CJK SC',sans-serif;color:#202d29;background:#edefe8}
*{box-sizing:border-box}body{margin:0}main{max-width:1080px;margin:0 auto;padding:42px 36px 62px}
header{border-top:5px solid #233e36;padding:24px 0 19px;border-bottom:1px solid #a6b7a8}
.brand{color:#426458;font-size:13px;font-weight:750;letter-spacing:.13em}.title{font-family:Georgia,'Noto Serif CJK SC',serif;font-weight:500;font-size:clamp(32px,6vw,62px);letter-spacing:-.04em;margin:13px 0}
.meta,small{color:#486052}.stats{display:flex;flex-wrap:wrap;gap:10px 30px;margin:24px 0}.stats b{font-family:Georgia,serif;font-size:29px;color:#184b3b}
h2{margin:32px 0 12px;font-size:21px}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:12px 10px;border-bottom:1px solid #c9d0c4;vertical-align:top}th{color:#4b5e53;font-size:12px;background:#e2e8dc}
tr{break-inside:avoid}td:first-child{white-space:nowrap}.fit,.short,.review{font-weight:750}.fit{color:#215a44}.short{color:#893e28}.review{color:#705619}
p{line-height:1.6}.notes{background:#f8f9f2;border-left:3px solid #8c9c7c;padding:10px 16px}.badge{display:inline-block;min-width:8ch}
main a{color:#164f38}summary{cursor:pointer;font-weight:bold}details{margin-top:24px} .scroll{overflow-x:auto}
@media(max-width:660px){main{padding:22px 13px}th,td{padding:8px 6px}.wide{min-width:650px}}
@media print{:root{background:white}main{padding:0;max-width:none}details{display:none}.scroll{overflow:visible}th{background:white}.stats{margin:12px 0}h2{break-after:avoid}}
"""
STATUS = {'fits':('fit','可翻'), 'short':('short','不足'), 'review':('review','排练确认')}


def report(data):
    def h(v):
        return escape(str(v))
    edges = data['boundaries']
    def badge(e):
        css, label = STATUS[e['status']]
        return f'<span class="{css} badge">{label}</span>'
    def timing(e):
        return f'{e["start"]:.3f}–{e["end"]:.3f} s'
    rows = []
    for p in data['pages']:
        if p['action'] == 'turn':
            e = edges[p['last']-1]
            detail = f'{badge(e)} {h(e["reason"])}<br><small>时段 {timing(e)} · 时长门限对应原速 {e["max_tempo_percent"]:.1f}% · 末音 {h("、".join(e["release"]) or "全小节休止")} · 入口 {h("、".join(e["attack"]) or "全小节休止")}</small>'
            duration = f'{e["seconds"]:.3f} s'
        else:
            detail = '同一跨页，可继续读下一页' if p['action']=='spread' else '终曲'
            duration = '—'
        rows.append(f'<tr><td>{p["page"]:02}</td><td>{h(p["first_label"])} → {h(p["last_label"])}<br><small>顺序 {p["first"]}–{p["last"]}</small></td><td>{duration}</td><td>{detail}</td></tr>')
    ledger = []
    for e in edges:
        ledger.append(f'<tr><td>{e["after_index"]} · {h(e["before_label"])} → {h(e["next_label"])}</td><td>{e["before"]:.3f} + {e["after"]:.3f}</td><td>{timing(e)}</td><td>{badge(e)}{h(e["reason"])}</td></tr>')
    layout = '单面，每页翻一次' if data['layout']=='single' else '双面，从右页开始'
    m, b = data['result'], data['fixed_fill']
    warnings = ''.join(f'<p>{h(v)}</p>' for v in data['warnings'])
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(data["title"])} · 谱隙翻页单</title><style>{CSS}</style><main>
<header><div class="brand">TURN REST ／ 演奏翻页单</div><h1 class="title">{h(data["title"])}</h1><div class="meta">{h(data["part"])}　·　{data["measures"]} 小节　·　{layout}　·　每页至多 {data["capacity"]} 小节　·　原速 {data["tempo_percent"]:g}%</div></header>
<div class="stats"><span><b>{m["pages"]}</b> 页</span><span><b>{m["turns"]}</b> 次翻页</span><span><b>{m["trouble"]}</b> 处需处理</span><span><b>{data["required_s"]:g}</b> 秒动作时间</span></div>
<h2>排版与排练</h2><div class="scroll"><table class="wide"><thead><tr><th>页</th><th>谱上小节</th><th>可用时长</th><th>页末动作与依据</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p>每页装满的对照方案共 {b["pages"]} 页，{b["trouble"]} 处需处理。排版谱 <b>marked.musicxml</b> 已写入建议断页。导入记谱软件时启用原分页，打印前检查实际行距与装订起始面。</p>
<div class="notes"><p>时段为从谱首起、按速度记号推算的秒数。速度百分比仅用于本单计时。先在原谱认清末音与下一个入口，再试翻。可用时段覆盖小节线两侧的实际休止。相邻两次物理翻页共同占用一个整休止小节时，各分一半。未选边界的逐线表数值表示单独在该处翻的机会。</p>{warnings}</div>
<details><summary>逐线核对（{len(edges)} 处）</summary><div class="scroll"><table class="wide"><thead><tr><th>顺序 · 摆位</th><th>线前 + 线后原始休止 / s</th><th>分配时段</th><th>判断</th></tr></thead><tbody>{''.join(ledger)}</tbody></table></div></details>
</main></html>"""
