"""Offline tactile-graphic preflight. See README for the supported SVG subset."""
import argparse, itertools, json, math, re
from collections import Counter
from html import escape
from pathlib import Path
import xml.etree.ElementTree as ET
from geometry import clearance
from svg_input import flatten

SVG='{http://www.w3.org/2000/svg}'
def num(value):
    n=float(value)
    if not math.isfinite(n): raise ValueError('非有限数值')
    return n

def read(path):
    raw=path.read_bytes()
    if len(raw)>2_000_000 or re.search(br'<!\s*(DOCTYPE|ENTITY)', raw, re.I): raise ValueError('拒绝 DTD、实体声明或超过 2 MB 的文档')
    root=ET.fromstring(raw)
    if root.tag!=SVG+'svg': raise ValueError('根元素须为 SVG')
    if any(e.tag in (SVG+'style',SVG+'script') for e in root.iter()): raise ValueError('请先移除脚本及样式表')
    if set(root.attrib)-{'width','height','viewBox','version'}: raise ValueError('根属性超出支持范围')
    def mm(s):
        if not s.endswith('mm'): raise ValueError('页幅须以 mm 标记')
        return num(s[:-2])
    w,h=map(mm,(root.attrib['width'],root.attrib['height']))
    x,y,vw,vh=map(num,root.attrib['viewBox'].replace(',',' ').split())
    if min(w,h,vw,vh)<=0 or not math.isclose(w/vw,h/vh,rel_tol=1e-10): raise ValueError('需要等比例正页幅')
    scale=w/vw

    items=[]
    manual=[]
    counts=Counter(e.get('id') for e in root.iter())
    for i,(e,(mult,shift),problem) in enumerate(flatten(root)):
        if problem:
            manual.append(problem)
            continue
        def pos(a,b):
            return ((complex(num(a),num(b))*mult+shift)-complex(x,y))*scale
        tag=e.tag.removeprefix(SVG)
        ident=e.get('id','')
        role=e.get('data-role')
        try:
            common={'id','data-role','data-family','data-track','fill','stroke','stroke-width','stroke-linecap','stroke-linejoin'}
            attrs={'circle':{'cx','cy','r'},'line':{'x1','y1','x2','y2'},'polyline':{'points'}}
            if tag not in attrs or set(e.attrib)-common-attrs[tag] or len(e): raise ValueError('未支持的图元、样式或分组（整组未测）')
            if not ident or counts[ident]!=1: raise ValueError('需要唯一 ID')
            if (role,tag) not in [('point','circle'),('grid','line'),('grid','polyline')]: raise ValueError('角色与图元不匹配')
            stroke=e.get('stroke','none')
            for paint in (stroke,e.get('fill','black')):
                if not re.fullmatch(r'none|black|white|#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?',paint): raise ValueError('仅支持纯色')
            sr=num(e.get('stroke-width','1'))*scale*abs(mult)/2 if stroke!='none' else 0
            if sr<0: raise ValueError('负描边')
            if tag=='circle':
                radius=num(e.attrib['r'])*scale*abs(mult)
                if radius<=0 or e.get('fill')=='none': raise ValueError('需实心点')
                pts=[pos(e.get('cx','0'),e.get('cy','0'))]
                rad=sr+radius
            else:
                if sr<=0 or e.get('stroke-linecap')!='round': raise ValueError('需圆端实线')
                if tag=='line': pts=[pos(e.get('x1','0'),e.get('y1','0')),pos(e.get('x2','0'),e.get('y2','0'))]
                else:
                    if e.get('fill')!='none' or e.get('stroke-linejoin')!='round': raise ValueError('折线需无填充和圆连接')
                    vals=e.attrib['points'].replace(',',' ').split()
                    if len(vals)<4 or len(vals)%2: raise ValueError('折线坐标无效')
                    pts=[pos(a,b) for a,b in zip(vals[::2],vals[1::2])]
                rad=sr
            if any(p.real-rad<0 or p.imag-rad<0 or p.real+rad>w or p.imag+rad>h for p in pts): raise ValueError('边缘超出页幅')
            items.append((ident,role,pts,rad,e.get('data-family'),e.get('data-track')))
        except (KeyError,ValueError) as ex: manual.append(f'{ident or tag+" #"+str(i+1)} · {ex}')
    return w,h,items,manual

def analyze(path):
    w,h,items,manual=read(path)
    rows=[]
    for a,b in itertools.combinations(items,2):
        point='point' in (a[1],b[1])
        if not point:
            if not a[4] or not b[4]:
                manual.append(f'{a[0]} / {b[0]} · 网格方向族缺失')
                continue
            if a[4]!=b[4] or (a[5] and a[5]==b[5]):
                manual.append(f'{a[0]} / {b[0]} · 异向网格或同一网线分段，人工确认连接')
                continue
        limit=3 if point else 10
        d,p,q=clearance(a[2],a[3],b[2],b[3])
        rows.append(dict(ids=[a[0],b[0]],gap_mm=d,limit_mm=limit,shortfall_mm=max(0,limit-d),below=d<limit-1e-9,
                         rule='3.4.3.11' if point else '3.4.3.9',strength='必须' if point else '推荐',
                         witness=[[p.real,p.imag],[q.real,q.imag]]))
    rows.sort(key=lambda r:(not r['below'],r['gap_mm']))
    return w,h,items,manual,rows

def render(path,out,medium):
    w,h,items,manual,rows=analyze(path)
    drawing=[]
    for ident,role,pts,rad,*_ in items:
        title='<title>'+escape(ident)+'</title>'
        if role=='point': drawing.append(f'<circle cx="{pts[0].real}" cy="{pts[0].imag}" r="{rad}" fill="#123c42">{title}</circle>')
        else:
            coords=' '.join(f'{p.real},{p.imag}' for p in pts)
            drawing.append(f'<polyline points="{coords}" fill="none" stroke="#719293" stroke-width="{rad*2}" stroke-linecap="round" stroke-linejoin="round">{title}</polyline>')
    table=[]
    marks=[]
    for i,r in enumerate(rows):
        a,b=r['witness']
        ids=escape(' / '.join(r['ids']))
        color='#b44221' if r['below'] else '#146d67'
        mark=f'<path d="M {a[0]} {a[1]} L {b[0]} {b[1]}" stroke="{color}" stroke-width=".55"/><circle cx="{a[0]}" cy="{a[1]}" r="1.1" fill="none" stroke="{color}" stroke-width=".45"/>'
        marks.append(f'<g id="pair-{i}" class="w {"issue" if r["below"] else ""}"><title>{ids}</title>{mark}</g>')
        table.append(f'<li data-pair="pair-{i}"><a href="#pair-{i}">{ids}</a><br><b>{r["gap_mm"]:.3f} mm</b> · {r["strength"]} {r["limit_mm"]} mm · §{r["rule"]} · '+(f'差 {r["shortfall_mm"]:.3f} mm' if r['below'] else '达到阈值')+'</li>')
    base=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><style>.w{{display:none}} .issue,.w:target{{display:inline}} svg:has(.w:target) .issue:not(:target){{display:none}} .w:target circle{{stroke-width:.9}}</style>'+''.join(drawing+marks)+'</svg>'
    out.mkdir(parents=True,exist_ok=False)
    (out/'proof.svg').write_text(base)
    (out/'measurements.json').write_text(json.dumps(dict(medium=medium,page_mm=[w,h],manual=manual,measurements=rows),ensure_ascii=False,indent=2))
    html='''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>凸线图净距尺 · 校样</title><style>*{box-sizing:border-box}body{margin:auto;max-width:1120px;padding:clamp(16px,4vw,48px);background:#f5f3ec;color:#183d40;font:16px/1.6 system-ui}h1{font: bold clamp(30px,5vw,56px)/1.1 serif;margin:.4em 0}main{display:grid;grid-template-columns:1fr 1fr;gap:32px}figure{margin:0;position:sticky;top:12px;align-self:start}svg{display:block;width:100%;height:auto;max-height:65vh;background:white;border:1px solid #819898}a{color:#165b5d}a:focus-visible{outline:3px solid #b44221}li{border-top:1px solid #b0bdb6;padding:8px 0;overflow-wrap:anywhere}ul{list-style:none;padding:0}figcaption{font-size:14px}@media(max-width:680px){main{display:block}figure{z-index:1;background:#f5f3ec}svg{max-height:33vh}}</style>'''
    html+=f'<header>压印前校样　/　{escape(medium)}<h1>凸线图净距尺</h1><p>{escape(path.name)}　·　{w:g} × {h:g} mm　·　{sum(r["below"] for r in rows)} 对低于阈值</p></header><main><figure>{base}<figcaption><strong id="selected" aria-live="polite">总览 · 全部不足处</strong><br>选择元素对可定位最近点。环为起点，短线为净距。<br><a id="external" href="proof.svg">打开矢量校样</a>　<a href="measurements.json">毫米清单</a></figcaption></figure><section><h2>逐对测量</h2><ul>'+''.join(table)+'</ul><h2>人工复核</h2><ul>'+''.join('<li>'+escape(m)+'</li>' for m in manual)+'</ul><p>请按所选介质试印，检查线高、点形和实际触读。</p></section></main></html>'
    script="""<style>li.current{background:#e2eae2;border-left:4px solid #146d67;padding-left:8px}#selected{overflow-wrap:anywhere}</style><script>
function update(){const id=location.hash.slice(1); const rows=[...document.querySelectorAll('[data-pair]')];
const selected=rows.find(row=>row.dataset.pair===id);
for(const row of rows)row.classList.toggle('current',row===selected);
document.querySelector('#external').setAttribute('href','proof.svg'+(selected?'#'+id:''));
document.querySelector('#selected').textContent=selected?selected.innerText.replace(/\\s+/g,' '):'总览 · 全部不足处';}
addEventListener('hashchange',update);update();</script>"""
    (out/'index.html').write_text(html.replace('</html>',script+'</html>'))
    print(f'{len(rows)} 对已测，{sum(r["below"] for r in rows)} 对低于阈值，{len(manual)} 项人工复核：{out}')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('svg',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--medium',default='微胶囊纸')
    a=parser.parse_args()
    try: render(a.svg,a.output,a.medium)
    except (ValueError,KeyError,ET.ParseError,OSError) as exc: parser.exit(2,f'无法生成校样：{exc}\n')
