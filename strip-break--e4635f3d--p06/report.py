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
    xmin,xmax=min(x for x,_ in points),max(x for x,_ in points)
    ymin,ymax=min(0,min(y for _,y in points)),max(y for _,y in points)
    def px(x):
        return 49 + (x-xmin)/(xmax-xmin)*567
    def py(y):
        return 184 - (y-ymin)/(ymax-ymin)*156
    def coords(ps):
        return ' '.join(f'{px(x):.2f},{py(y):.2f}' for x,y in ps)
    a,b=r['start_sample']-1,r['peak_sample']-1
    region=points[a:b+1]
    start,peak=points[a],points[b]
    area=[(start[0],0),*region,(peak[0],0)]
    lines=[]
    for i in range(5):
        x=xmin+(xmax-xmin)*i/4
        lines.append(f'<path d="M{px(x)} 28V184" class="grid"/><text x="{px(x)}" y="203" text-anchor="middle">{num(x)}</text>')
        y=ymin+(ymax-ymin)*i/4
        lines.append(f'<path d="M49 {py(y)}H616" class="grid"/><text x="42" y="{py(y)+4}" text-anchor="end">{num(y)}</text>')
    def trace(ps,style):
        return f'<polyline points="{coords(ps)}" class="{style}"/>'
    symbol=''
    if r['break_sample']:
        x,y=points[r['break_sample']-1]
        symbol=f'<path d="M{px(x)-5} {py(y)-5}l10 10m0 -10l-10 10" class="break"/>'
    return f"""<svg viewBox="0 0 650 228" role="img" aria-label="{h(m['id'])} 拉伸曲线及峰前积分区域">
    {''.join(lines)}<polygon points="{coords(area)}" class="area"/>{trace(points[:a+1],'tail')}{trace(points[b:],'tail')}{trace(region,'trace')}
    <circle cx="{px(peak[0])}" cy="{py(peak[1])}" r="5" class="peak"/>{symbol}
    <text x="49" y="15">{h(m['y_unit'])}</text><text x="616" y="222" text-anchor="end">{'应变' if m['x_mode']=='stress-strain' else '伸长'} ({h(m['x_unit'])})</text></svg>"""

CSS="""
*{box-sizing:border-box}body{margin:0;background:#f1f0e9;color:#1d3130;font:15px/1.5 system-ui,sans-serif}
main{max-width:1080px;margin:0 auto;padding:42px 30px 65px}header{border-top:6px solid #0c635b;border-bottom:1px solid #acc2ba;padding:22px 0 24px}
h1,h2,h3,p{margin:0}h1{font-size:clamp(1.7rem,4vw,3.25rem);letter-spacing:-.045em;line-height:1.13;margin:7px 0 12px}
h2{font-size:1.45rem;letter-spacing:-.025em;margin:32px 0 12px}h3{font-size:1.15rem}a{color:#005954}
.kicker,.muted,footer{color:#4d605c}.kicker{font-size:.8rem;font-weight:700;letter-spacing:.08em}header p{font-size:1.04rem}
section,article,.box{min-width:0}article{margin:14px 0;background:#fff;border:1px solid #cbd7cf;padding:20px;border-radius:5px}
.pair{display:grid;grid-template-columns:1.7fr 1fr;align-items:center;gap:24px}.slim{margin:10px 0}.line{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
table{width:100%;border-collapse:collapse;font-size:.92rem;font-variant-numeric:tabular-nums}td,th{border-bottom:1px solid #d3dbd4;padding:7px 3px;text-align:left;font-weight:400}th{color:#48615b;font-weight:600}
td:last-child,th:last-child{text-align:right}strong{font-weight:700}.cohort{font-size:.85rem;color:#4d605c;margin:3px 0 10px}
svg{display:block;width:100%;height:auto}svg text{fill:#52655e;font:13px system-ui,sans-serif}.grid{fill:none;stroke:#d8dfda;stroke-width:1}
.area{fill:#a4d6c4;fill-opacity:.62}.trace,.tail,.break{fill:none;stroke-width:2.5;stroke-linejoin:round}.trace{stroke:#00645c}.tail{stroke:#785d43;stroke-dasharray:6 3}.peak{fill:#fff;stroke:#00645c;stroke-width:2}.break{stroke:#a34b21;stroke-width:3}
.legend{font-size:.85rem;color:#51615b}.metrics{display:grid;grid-template-columns:1fr 1fr;gap:10px 18px}.metrics small,.metrics b{display:block}.metrics b{font-size:1.3rem;font-variant-numeric:tabular-nums}
.note{padding:9px 12px;border-left:3px solid #85aa9d;background:#f1f5f1;margin-top:12px;overflow-wrap:anywhere}summary{cursor:pointer;color:#005954;padding:8px 0}
footer{border-top:1px solid #abbab1;padding-top:13px;overflow-wrap:anywhere;font-size:.84rem} :focus-visible{outline:3px solid #a24d1c}
@media(max-width:680px){main{padding:20px 14px 36px}.pair{grid-template-columns:1fr;gap:8px}article{padding:13px}h2{margin-top:24px}td,th{padding:5px 2px;font-size:.84rem}}
@media print{body{background:white}main{padding:0}article{break-inside:avoid}summary{display:none}header{padding-top:4px}details{display:block}}
"""

def html(doc):
    rows=[result(m) for m in doc['members'].values()]
    counts={k:sum(r['status']==k for r in rows) for k in STATUS}
    parts=[f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{h(doc['batch'])} · 纸条断点</title><style>{CSS}</style><main><header>
    <div class="kicker">纸条断点 ／ 纸品拉伸批次报告</div><h1>{h(doc['batch'])}</h1>
    <p>{len(rows)} 条曲线　·　纳入 {counts['accept']}　·　重测 {counts['reject']}　·　待复核 {counts['pending']}</p></header>
    <h2>方向统计</h2><p class="muted">按方法和试验条件分组。每个数值附有效条数，断裂伸长只计有观察记录的样本。组内样本标准差见 groups.csv。</p>"""]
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
    parts.append("<h2>逐条复核</h2><p class='legend'>青色填充为起算点至首次最大力的面积；虚线保留积分区间外的原始轨迹。○ 峰值　× 人工断裂记录</p>")
    for r in rows:
        m=doc['members'][r['id']]
        items=''.join(f"<div><small>{v}</small><b>{num(r[k])}</b></div>" for k,v in LABELS.items())
        parts.append(f"""<article><div class="line"><h3>{h(r['id'])}　{r['direction']}</h3><strong>{STATUS[r['status']]}</strong></div>
        <div class="pair"><div>{graph(m,r)}</div><div class="metrics">{items}</div></div>
        <p class="slim">样点 {r['start_sample']} → {r['peak_sample']} ／ 共 {len(m['points'])} 点　·　峰值 {num(r['peak_load'])} {r['load_unit']}　·　峰后 {r['tail_samples']} 点　·　峰值搜索至 {r['search_end']}　·　断裂样点 {r['break_sample'] or '未记录'}</p>
        <div class="note">{h(m['observation'] or '无现场观察记录')}<br>复核记录　{h(r['review_note'] or '尚未复核')} {h(r['reason'])}</div>
        <details><summary>查看起算载荷与功</summary>起算载荷 {num(r['start_load'])} {r['load_unit']}，保留载荷基线。峰前功 {num(r['work_J'])} J。强度指数 {num(r['tensile_index_Nm_g'])} N·m/g，吸能指数 {num(r['tea_index_J_g'])} J/g。</details></article>""")
    parts.append("<h2>重测清单</h2>")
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
