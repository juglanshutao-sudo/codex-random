"""A self-contained, printable review record with physical units and the integration boundary."""
import csv
import os
import tempfile
from html import escape
from pathlib import Path
from tensile import COHORT, METRICS, RESULTS, Invalid, digest, groups, result, write_session

STATUS={"pending":"待复核","accept":"纳入","reject":"重测"}
LABELS={"strength_kN_m":"抗张强度 · kN/m","peak_strain_pct":"峰值处伸长 · %",
        "tea_J_m2":"抗张吸能 · J/m²","break_strain_pct":"断裂伸长 · %"}

def num(v):
    return "—" if v is None else f"{v:.5g}"

def h(v):
    return escape(str(v), quote=True)

def graph(m,r):
    points=m['points']
    if not points:
        return "<p class='note'>无原始样点。</p>"
    xmin,xmax=min(x for x,_ in points),max(x for x,_ in points)
    ymin,ymax=min(0,min(y for _,y in points)),max(0,max(y for _,y in points))
    if xmax==xmin:
        xmin,xmax=xmin-.5,xmax+.5
    if ymin==ymax:
        ymin,ymax=ymin-.5,ymax+.5
    def px(x):
        return 56 + (x-xmin)/(xmax-xmin)*560
    def py(y):
        return 184 - (y-ymin)/(ymax-ymin)*156
    def coords(ps):
        return ' '.join(f'{px(x):.2f},{py(y):.2f}' for x,y in ps)
    def trace(ps,style):
        return f'<polyline points="{coords(ps)}" class="{style}"/>'
    lines=[]
    for i in range(5):
        x=xmin+(xmax-xmin)*i/4
        y=ymin+(ymax-ymin)*i/4
        tick="minor" if i%2 else "major"
        lines.append(f'<path d="M{px(x)} 28V184" class="grid"/><text class="{tick}" x="{px(x)}" y="203" text-anchor="middle">{x:.3g}</text>')
        lines.append(f'<path d="M56 {py(y)}H616" class="grid"/><text class="{tick}" x="52" y="{py(y)+4}" text-anchor="end">{y:.3g}</text>')
    drawable=trace(points,'tail')
    if r['peak_sample'] is not None:
        a,b=r['start_sample']-1,r['peak_sample']-1
        region=points[a:b+1]
        start,peak=points[a],points[b]
        area=[(start[0],0),*region,(peak[0],0)]
        stop=r['search_end']
        drawable=(f'<polygon points="{coords(area)}" class="area"/>'
                  +trace(points[:a+1],'tail')+trace(points[b:stop],'tail')
                  +trace(points[stop-1:],'outside')+trace(region,'trace')
                  +f'<circle cx="{px(peak[0])}" cy="{py(peak[1])}" r="5" class="peak"/>')
    elif len(points)==1:
        drawable+=f'<circle cx="{px(points[0][0])}" cy="{py(points[0][1])}" r="3" fill="#795e43"/>'
    symbol=''
    if r['break_sample']:
        x,y=points[r['break_sample']-1]
        symbol=f'<path d="M{px(x)-5} {py(y)-5}l10 10m0 -10l-10 10" class="break"/>'
    return f"""<svg viewBox="0 0 650 228" role="img" aria-label="{h(m['id'])} 拉伸曲线及峰前积分区域">
    {''.join(lines)}{drawable}{symbol}
    <text x="49" y="15">{h(m['y_unit'])}</text><text x="616" y="222" text-anchor="end">{'应变' if m['x_mode']=='stress-strain' else '伸长'} ({h(m['x_unit'])})</text></svg>"""

CSS="""
*{box-sizing:border-box}body{margin:0;background:#f1f0e9;color:#1d3130;font:15px/1.5 system-ui,sans-serif}
main{max-width:1080px;margin:0 auto;padding:42px 30px 65px}header{border-top:6px solid #0c635b;border-bottom:1px solid #acc2ba;padding:22px 0 24px}
h1,h2,h3,p{margin:0}h1{font-size:clamp(1.7rem,4vw,3.25rem);letter-spacing:-.045em;line-height:1.13;margin:7px 0 12px}
nav{display:flex;gap:18px;flex-wrap:wrap;margin:14px 0}nav a{padding:5px 0}h2{font-size:1.45rem;letter-spacing:-.025em;margin:32px 0 12px}h3{font-size:1.15rem}a{color:#005954}
.kicker,.muted,footer{color:#4d605c}.kicker{font-size:.8rem;font-weight:700;letter-spacing:.08em}header p{font-size:1.04rem}
section,article,.box{min-width:0}article{margin:14px 0;background:#fff;border:1px solid #cbd7cf;padding:20px;border-radius:5px}
.pair{display:grid;grid-template-columns:1.7fr 1fr;align-items:center;gap:24px}.slim{margin:10px 0}.line{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
table{width:100%;border-collapse:collapse;font-size:.92rem;font-variant-numeric:tabular-nums}td,th{border-bottom:1px solid #d3dbd4;padding:7px 3px;text-align:left;font-weight:400}th{color:#48615b;font-weight:600}
td:last-child,th:last-child{text-align:right}strong{font-weight:700}.cohort{font-size:.85rem;color:#4d605c;margin:3px 0 10px}
svg{display:block;width:100%;height:auto}svg text{fill:#52655e;font:13px system-ui,sans-serif}.grid{fill:none;stroke:#d8dfda;stroke-width:1}
.area{fill:#a4d6c4;fill-opacity:.62}.trace,.tail,.break,.outside{fill:none;stroke-width:2.5;stroke-linejoin:round}.trace{stroke:#00645c}.tail{stroke:#785d43;stroke-dasharray:6 3}.outside{stroke:#77837e;stroke-dasharray:2 5}.peak{fill:#fff;stroke:#00645c;stroke-width:2}.break{stroke:#a34b21;stroke-width:3}
.legend{font-size:.85rem;color:#51615b}.metrics{display:grid;grid-template-columns:1fr 1fr;gap:10px 18px}.metrics small,.metrics b{display:block}.metrics b{font-size:1.3rem;font-variant-numeric:tabular-nums}
.note{padding:9px 12px;border-left:3px solid #85aa9d;background:#f1f5f1;margin-top:12px;overflow-wrap:anywhere}summary{cursor:pointer;color:#005954;padding:8px 0}
footer{border-top:1px solid #abbab1;padding-top:13px;overflow-wrap:anywhere;font-size:.84rem} :focus-visible{outline:3px solid #a24d1c}
@media(max-width:680px){svg text{font-size:20px}svg .minor{display:none}main{padding:20px 14px 36px}.pair{grid-template-columns:1fr;gap:8px}article{padding:13px}h2{margin-top:24px}td,th{padding:5px 2px;font-size:.84rem}}
@media print{body{background:white}main{padding:0}article{break-inside:avoid}summary{display:none}header{padding-top:4px}details{display:block}}
"""

def event_table(m, r):
    points=m['points']
    if not points:
        return ''
    events={}
    def add(i,label):
        if i is not None:
            events.setdefault(i,[]).append(label)
    add(1,'采集开始')
    add(r['start_sample'],'起算')
    add(r['peak_sample'],'首次峰')
    add(r['break_sample'],'人工断裂')
    add(r['search_end'],'搜索末点')
    if r['search_end']<len(points):
        after=range(r['search_end'],len(points))
        add(max(after,key=lambda i:points[i][1])+1,'窗口外最高读数')
    add(len(points),'采集结束')
    rows=''.join(f"<tr><td>#{i}　{h(' / '.join(events[i]))}</td><td>{num(points[i-1][0])}</td>"
                 f"<td>{num(points[i-1][1])}</td></tr>" for i in sorted(events))
    quantity="应变" if m['x_mode']=='stress-strain' else "伸长"
    load="应力" if m['x_mode']=='stress-strain' else "力"
    return (f"<details><summary>复核关键样点</summary><table><thead><tr><th>样点及依据</th><th>{quantity} ({h(m['x_unit'])})</th>"
            f"<th>{load} ({h(m['y_unit'])})</th></tr></thead><tbody>{rows}</tbody></table></details>")

def html(doc):
    rows=[result(m) for m in doc['members'].values()]
    counts={k:sum(r['status']==k for r in rows) for k in STATUS}
    parts=[f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{h(doc['batch'])} · 纸条断点</title><style>{CSS}</style><main><header>
    <div class="kicker">纸条断点 ／ 纸品拉伸批次报告</div><h1>{h(doc['batch'])}</h1>
    <p>{len(rows)} 份记录　·　可计算 {sum(r['calculation']=='available' for r in rows)}　·　纳入 {counts['accept']}　·　重测 {counts['reject']}　·　待复核 {counts['pending']}</p></header>
    <nav aria-label="报告章节"><a href="#groups">方向统计</a>　<a href="#curves">逐条复核</a>　<a href="#retests">重测清单</a></nav>
    <h2 id="groups">方向统计</h2><p class="muted">按方法和试验条件分组。每个数值附有效条数，断裂伸长只计有观察记录的样本。组内样本标准差见 groups.csv。</p>"""]
    buckets={}
    for g in groups(doc):
        key=tuple(g[k] for k in COHORT)
        buckets.setdefault(key,{})[(g['population'],g['metric'])]=g
    for key, vals in buckets.items():
        method,mode,span,width,thick,weight,speed,temp,rh,d=key
        conditions=f"夹距 {num(span)} mm · 宽 {num(width)} mm · 厚 {num(thick)} mm · 定量 {num(weight)} g/m² · {num(speed)} mm/min · {num(temp)} °C · {num(rh)}% RH"
        parts.append(f"<article><h3>{d}　{h(method)}</h3><p class='cohort'>{conditions} · {mode}</p><table><thead><tr><th>指标</th><th>剔除前均值 (n)</th><th>纳入均值 (n)</th></tr></thead><tbody>")
        for metric in METRICS:
            cells="".join(f"<td>{num(vals[(pop,metric)]['mean'])} ({vals[(pop,metric)]['n']})</td>" for pop in ("all","accepted"))
            parts.append(f"<tr><td>{LABELS[metric]}</td>{cells}</tr>")
        parts.append("</tbody></table></article>")
    parts.append("<h2 id='curves'>逐条复核</h2><p class='legend'>青色填充为起算点至首次峰点的面积。棕虚线为峰前预载或峰后曲线，灰点线为搜索窗口之后的记录。○ 峰值　× 人工断裂</p>")
    for r in rows:
        m=doc['members'][r['id']]
        items=''.join(f"<div><small>{v}</small><b>{num(r[k])}</b></div>" for k,v in LABELS.items())
        is_force=m['x_mode']=="force-extension"
        channel="力–伸长输入" if is_force else "应力–应变输入 · 原始峰力缺测"
        peak_label="峰力" if is_force else "峰应力"
        sample_note=(f"起算 #{r['start_sample']} · {peak_label} #{r['peak_sample']}，{num(r['peak_load'])} {r['load_unit']} · "
                     f"峰后 {r['tail_samples']} 点" if r['peak_sample'] else "未确定可积分加载段，保留原始轨迹")
        fracture=f"人工断裂 #{r['break_sample']}" if r['break_sample'] else "人工断裂样点未记录"
        diag=f"<p class='note'><b>曲线诊断</b>　{h(r['diagnostic'])}</p>" if r['diagnostic'] else ""
        parts.append(f"""<article id="strip-{h(r['id'])}"><div class="line"><h3>{h(r['id'])}　{r['direction']}</h3><strong>{STATUS[r['status']]}</strong></div>
        <p class="cohort">{channel}　·　{h(m['method'])}</p><div class="pair"><div>{graph(m,r)}</div><div class="metrics">{items}</div></div>
        <p class="slim">{sample_note}　·　{fracture}　·　搜索至 #{r['search_end']} ／ 原始 {len(m['points'])} 点</p>{diag}
        <div class="note"><b>现场观察</b>　{h(m['observation'] or '未记录')}<br><b>复核记录</b>　{h(r['review_note'] or '尚未复核')} {h(r['reason'])}</div>
        {event_table(m,r)}<details><summary>查看起算载荷与功</summary>起算载荷 {num(r['start_load'])} {r['load_unit']}，保留载荷基线。峰前功 {num(r['work_J'])} J。强度指数 {num(r['tensile_index_Nm_g'])} N·m/g，吸能指数 {num(r['tea_index_J_g'])} J/g。</details></article>""")
    parts.append("<h2 id='retests'>重测清单</h2>")
    rejected=[r for r in rows if r['status']=='reject']
    if rejected:
        parts.extend(f"<p>{h(r['id'])}　{r['direction']}　{h(r['reason'])}</p>" for r in rejected)
    else:
        parts.append("<p>本次无已剔除试条。</p>")
    if doc.get('source'):
        parts.append(f"<h2>测量来源</h2><p class='note'>{h(doc['source'])}</p>")
    parts.append(f"<footer>档案 SHA-256 · {digest(doc)}<br>session.json 含原始数列、条件与历次裁决。— 表示缺少测量依据。</footer></main></html>")
    return ''.join(parts)

def save_csv(folder,name,fields,rows):
    with (folder/name).open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
        writer.writeheader()
        for row in rows:
            safe={k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v)
                  for k,v in row.items()}
            writer.writerow(safe)

def export(doc,target):
    if target.exists():
        raise Invalid("导出目录已存在，另选新目录")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        out=Path(tmp)/'batch'
        out.mkdir()
        write_session(doc,out/'session.json')
        rows=[result(m) for m in doc['members'].values()]
        save_csv(out,"specimens.csv",RESULTS,rows)
        save_csv(out,"groups.csv",(*COHORT,'population','metric','n','mean','sd'),groups(doc))
        save_csv(out,"retests.csv",("id","direction","method","observation","reason","review_note"),
                 ({k:r[k] for k in ('id','direction','method','observation','reason','review_note')}
                  for r in rows if r['status']=='reject'))
        (out/'report.html').write_text(html(doc),encoding='utf-8')
        os.rename(out,target)
