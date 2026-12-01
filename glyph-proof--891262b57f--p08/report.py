"""Self-contained paired proofs drawn from the measured outlines and positions."""
from collections import defaultdict
from fractions import Fraction
from html import escape

LABELS = {'source_notdef':'原字体缺字','candidate_notdef':'交付字体缺字','cluster_layout':'簇结构',
          'outline':'轮廓','advance':'前移','offset':'偏移'}


def draw_run(font, glyphs, changed):
    pen_x=pen_y=0.
    extent=[0.,-820.,1.,220.]
    paths=[]
    scale=1000/font.em
    for glyph in glyphs:
        ax,ay,dx,dy=(1000*float(Fraction(n)) for n in glyph['pos_em'])
        _,path,bounds=font.geometry(glyph['gid'])
        x,y=pen_x+dx,pen_y+dy
        if bounds:
            x0,y0,x1,y1=bounds
            extent=[min(extent[0],x+x0*scale),min(extent[1],-y-y1*scale),
                    max(extent[2],x+x1*scale),max(extent[3],-y-y0*scale)]
        if path:
            style=' class="changed"' if glyph['cluster'] in changed else ''
            paths.append(f'<path{style} transform="translate({x:g} {-y:g}) scale({scale:g} {-scale:g})" d="{path}"/>')
        pen_x+=ax
        pen_y+=ay
        extent[0]=min(extent[0],pen_x)
        extent[2]=max(extent[2],pen_x)
    return ''.join(paths),extent


def pair(fonts,row):
    changed={i for d in row['differences'] for i in range(*d['span'])}
    runs=[draw_run(f,row[role],changed) for f,role in zip(fonts,('source','candidate'))]
    left=min(e[0] for _,e in runs)-65
    right=max(e[2] for _,e in runs)+65
    top=min(e[1] for _,e in runs)-45
    bottom=max(e[3] for _,e in runs)+25
    viewbox=f'{left:g} {top:g} {right-left:g} {bottom-top:g}'
    figures=[]
    for label,(paths,_) in zip(('原字体','交付字体'),runs):
        figures.append(f'<figure><figcaption>{label}</figcaption><svg viewBox="{viewbox}" '
                       f'role="img" aria-label="{label}排印样张" preserveAspectRatio="xMinYMid meet">'
                       f'<line x1="{left:g}" y1="0" x2="{right:g}" y2="0"/>{paths}</svg></figure>')
    return '<div class="pair">'+''.join(figures)+'</div>'


def measurement(label, source, candidate):
    """Retain exact rational em in the title and show compact decimals on paper."""
    def number(value):
        rounded = f'{float(value):.5f}'.rstrip('0').rstrip('.')
        return f'<span title="{value} em">{rounded}</span>'

    delta = candidate - source
    sign = '+' if delta > 0 else ''
    return (f'<div class="measure"><span>{label}</span> <code>{number(source)} → '
            f'{number(candidate)} em</code> <small>Δ {sign}{number(delta)} em</small></div>')


def metrics(difference, groups):
    lo,hi = difference['span']
    runs = []
    for group in groups:
        indices = sorted((i, g) for c in range(lo,hi) for i,g in group.get(c,()))
        runs.append([[Fraction(v) for v in glyph['pos_em']] for _,glyph in indices])
    left,right = runs
    measures = []
    if 'advance' in difference['reasons']:
        for axis,label in enumerate(('区间前移 X','区间前移 Y')):
            a,b = (sum((pos[axis] for pos in run), Fraction()) for run in runs)
            if a != b:
                measures.append(measurement(label,a,b))
    if len(left) == len(right):
        for i,(a,b) in enumerate(zip(left,right),1):
            for axis,label in enumerate(('前移 X','前移 Y','偏移 X','偏移 Y')):
                if a[axis] != b[axis] and (axis>=2 or len(left)>1):
                    measures.append(measurement(f'字形 {i} {label}',a[axis],b[axis]))
    return ''.join(measures)


def section(fonts,row):
    diffs=row['differences']
    cls='blocked' if diffs else 'passed'
    status='有差异' if diffs else '通过'
    feature=', '.join(f'{k}={v}' for k,v in row['features'].items()) or '默认功能'
    details=[]
    groups=[]
    for role in ('source','candidate'):
        group=defaultdict(list)
        for i,glyph in enumerate(row[role]):
            group[glyph['cluster']].append((i,glyph))
        groups.append(group)
    for d in diffs:
        labels='、'.join(LABELS[r] for r in d['reasons'])
        lo,hi=d['span']
        details.append(f'<li><code>[{lo}, {hi})</code> <bdi>{escape(d["text"])}</bdi> · {labels}{metrics(d,groups)}</li>')
    note=''
    if diffs:
        note='<details><summary>查看差异位置 · '+str(len(diffs))+'</summary><ul>'+''.join(details)+'</ul></details>'
    text=escape(row['text'])
    return (f'<article class="{cls}"><div class="rowhead"><h2><bdi>{text}</bdi></h2>'
            f'<span class="status">{status}</span></div><p class="meta">{escape(row["id"])} · '
            f'{escape(row["script"])} / {escape(row["language"])} / {escape(row["direction"])} · '
            f'{escape(feature)}</p>{pair(fonts,row)}{note}</article>')


CSS="""
*{box-sizing:border-box}html{font-family:"Noto Sans CJK SC",system-ui,sans-serif;color:#292b26;background:#f5f3eb}
body{max-width:1130px;margin:auto;padding:46px clamp(16px,5vw,72px) 80px}header{border-top:5px solid #292b26;padding-top:23px}
h1,h2,p,figure,ul{margin:0}h1{font:bold clamp(32px,5vw,62px)/1.25 "Noto Serif CJK SC",serif;letter-spacing:-.055em}
.heading,.rowhead,.bar{display:flex;align-items:center;justify-content:space-between;gap:16px}.heading{align-items:flex-end}
.stats{font-size:15px;white-space:nowrap}.stats strong{font:700 31px/1 Georgia,serif;color:#9b3623}
.files{display:flex;gap:.55em;flex-wrap:wrap;align-items:center;margin:20px 0 26px;font:15px monospace;overflow-wrap:anywhere;color:#4d5249}
.bar{border-block:1px solid #8a8d7d;padding:9px 0;margin-bottom:8px}.bar div{display:flex;gap:4px}
button{cursor:pointer;border:0;background:transparent;color:inherit;padding:9px 12px;font:inherit;font-size:14px}
button[aria-pressed=true]{background:#2f3e35;color:white}button:focus-visible,summary:focus-visible{outline:3px solid #ae4c22;outline-offset:2px}
article{padding:27px 0;border-bottom:1px solid #a2a698}h2{font:600 30px/1.24 "Noto Serif CJK SC",Georgia,serif;overflow-wrap:anywhere;min-width:0}
.status{font-size:13px;color:#3d5848;white-space:nowrap}.blocked .status,.changed{color:#993a25;fill:#993a25}
.status:before{content:"✓ ";font-weight:700}.blocked .status:before{content:"! ";font-weight:700}
.meta{margin:7px 0 12px;font:13px/1.5 monospace;color:#575d53;overflow-wrap:anywhere}.pair{display:grid;grid-template-columns:1fr 1fr;border:1px solid #d1d0c4;background:#fffcf5}
figure{min-width:0;padding:12px 16px}figure+figure{border-left:1px solid #d1d0c4}figcaption{font-size:12px;color:#555d52;margin-bottom:3px}
svg{width:100%;height:82px;display:block;fill:#27322c}line{stroke:#b6b7a8;stroke-width:1;vector-effect:non-scaling-stroke}
details{margin-top:10px}summary{cursor:pointer;width:fit-content;padding:5px 0;color:#81351f;font-size:14px}li{margin-top:6px;font-size:14px}
.measure{display:flex;align-items:baseline;gap:.6em;flex-wrap:wrap;margin:.3em 0;color:#394d40}
.measure code,.measure small{font:12px/1.7 monospace}.measure small{color:#594c42}
footer,#empty{margin-top:24px;color:#51574c;font-size:13px}#empty[hidden],article[hidden]{display:none}
@media(max-width:540px){body{padding-top:20px}.heading{display:block}.stats{margin-top:11px}.files{font-size:13px;margin:13px 0}
article{padding:18px 0}figure{padding:8px}svg{height:66px}h2{font-size:26px}.bar{gap:4px}.bar div{gap:0}button{padding:8px}.meta{font-size:12px}}
@media print{body{padding:0;color:black;background:white}.bar,summary{display:none}.pair{break-inside:avoid}article{break-inside:avoid}details::details-content{display:block}}
"""


def document(data,fonts):
    rows=data['rows']
    blocked=data['summary']['blocked']
    sections=''.join(section(fonts,row) for row in rows)
    src,sub=(escape(data[k]['filename']) for k in ('source','candidate'))
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>字体子集校样 · {sub}</title>
<style>{CSS}</style><body><header><div class="heading"><h1>字体子集校样</h1>
<p class="stats"><strong>{blocked}</strong> 项差异样文 / 共 {len(rows)} 项</p></div>
<p class="files"><span>{src}</span><span aria-hidden="true">→</span><span>{sub}</span></p></header>
<nav class="bar" aria-label="样文筛选"><div><button data-filter="all" aria-pressed="true">全部样文</button>
<button data-filter="blocked" aria-pressed="false">仅看差异</button></div></nav>
<main>{sections}<p id="empty" hidden>全部样文通过。</p></main>
<footer>HarfBuzz {escape(data['harfbuzz'])} · 区间采用从 0 起算的 Unicode 码点，右端不包含在内。</footer>
<script>
const buttons=Array.from(document.querySelectorAll('button[data-filter]'));
for(const button of buttons) button.addEventListener('click',()=>{{
 const only=button.dataset.filter==='blocked';
 buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
 document.querySelectorAll('article').forEach(r=>r.hidden=only && !r.classList.contains('blocked'));
 document.querySelector('#empty').hidden=!only || !!document.querySelector('article.blocked');
}});
</script></body></html>"""
