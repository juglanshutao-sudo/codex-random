"""A single printable SVG worksheet. All labels are generated locally."""
from math import ceil,floor
from html import escape
from profile_io import EVENTS, PHASES

def svg_sheet(a,b,stats,pieces,gaps):
    ink,red,blue,grid = '#292720','#974021','#216075','#d7cfc0'
    l,r,top,bottom = 95,979,164,412
    width = (r-l)/3
    root = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="734" viewBox="0 0 1040 734" role="img" aria-labelledby="title desc">',
            '<title id="title">两锅之间 · 烘焙批次对照</title><desc id="desc">三个阶段等宽。两行原时间位于曲线下方。斜纹为至少一批缺测。</desc>',
            '<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M-2 2L2 -2 M0 7L7 0 M5 9L9 5" stroke="#b2a695" stroke-width="1"/></pattern></defs>',
            '<rect width="1040" height="734" fill="#faf7ee"/>',
            '<g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif">']
    def line(x,y,xx,yy,color=grid,stroke=1,dash=''):
        root.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{xx:.2f}" y2="{yy:.2f}" stroke="{color}" stroke-width="{stroke}" stroke-dasharray="{dash or "none"}"/>')
    def txt(x,y,s,size=15,color=ink,anchor='start',bold=400):
        root.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" font-weight="{bold}" text-anchor="{anchor}">{escape(str(s))}</text>')
    def short(s,n=20):
        return s if len(s)<=n else s[:n-1]+'…'
    def timer(t):
        sign = '−' if t < 0 else ''
        m, sec = divmod(round(abs(t),2),60)
        rest = f'{sec:05.2f}'.rstrip('0').rstrip('.') if sec%1 else f'{int(sec):02d}'
        return f'{sign}{int(m):02d}:{rest}'
    txt(48,58,'两锅之间',35,bold=700)
    txt(236,55,'按烘焙事件对齐的豆温记录' if a.source['temperature_column']==b.source['temperature_column']=='BT' else '按烘焙事件对齐的温度记录',17)
    for n,(p,c) in enumerate(((a,red),(b,blue))):
        xx = 49+n*392
        line(xx,92,xx+32,92,c,3,'' if n==0 else '6 3')
        name = ('基准批','复烘批')[n] if p.name=='AB'[n] else short(p.name)
        txt(xx+42,98,f'{"AB"[n]}  {name}',16,c,bold=600)
    root.append('<rect x="828" y="81" width="23" height="16" fill="url(#hatch)"/>')
    txt(862,95,'共同覆盖缺口',15)
    values = [row[k] for row in pieces for k in ('A0_C','A1_C','B0_C','B1_C') if row[k] is not None]
    lo = floor(min(values)/10)*10 if values else 0
    hi = ceil(max(values)/10)*10 if values else 100
    hi = max(hi,lo+10)
    def y(t):
        return bottom-(bottom-top)*(t-lo)/(hi-lo)
    for n in range(5):
        val = lo+(hi-lo)*n/4
        line(l,y(val),r,y(val));txt(l-14,y(val)+5,f'{val:g}',13,anchor='end')
    txt(48,148,'°C',15)
    for i,phase in enumerate(PHASES):
        x = l+i*width
        txt(x+width/2,148,phase,18,anchor='middle',bold=600)
        for gap in (g for g in gaps if g['phase']==phase):
            root.append(f'<rect x="{x+width*gap["p0"]:.2f}" y="{top}" width="{width*(gap["p1"]-gap["p0"]):.2f}" height="{bottom-top}" fill="url(#hatch)"/>')
        rows = [row for row in pieces if row['phase']==phase]
        for label,color,dash in [('A',red,'none'),('B',blue,'7 3')]:
            path,start_segment = [],True
            for row in rows:
                if row[label+'_gap']:
                    start_segment = True
                    continue
                if start_segment:
                    path.append(f'M{x+width*row["p0"]:.2f} {y(row[label+"0_C"]):.2f}')
                path.append(f'L{x+width*row["p1"]:.2f} {y(row[label+"1_C"]):.2f}')
                start_segment = False
            root.append(f'<path d="{" ".join(path)}" fill="none" stroke="{color}" stroke-width="2.7" stroke-dasharray="{dash}" stroke-linejoin="round"/>')
    txt(32,467,'A 原钟',14,red);txt(32,492,'B 原钟',14,blue)
    for i,(ev,cn) in enumerate(zip(EVENTS,('投豆','转黄','一爆','出豆'))):
        x = l+i*width
        line(x,top,x,bottom+8,'#8f8677',1,'3 3')
        txt(x,440,cn,15,anchor='middle',bold=650)
        txt(x,467,timer(a.anchors[i]),14,red,'middle')
        txt(x,492,timer(b.anchors[i]),14,blue,'middle')
    line(48,515,992,515,'#827866')
    cols = [50,267,390,519,660,817,964]
    for x,title in zip(cols,('阶段','A 时长','B 时长','B−A 秒','共同覆盖','平均 |Δ| °C','均差 °C')):
        txt(x,548,title,15,anchor='start' if x==50 else 'end')
    for i,s in enumerate(stats):
        yy = 584+i*39
        def f(v): return '—' if v is None else f'{(0.0 if abs(v)<0.005 else v):.2f}'
        items=(s['phase'],timer(s['A_s']),timer(s['B_s']),f'{s["delta_s"]:+g}',f'{s["common_fraction"]:.1%}',f(s['mean_abs_C']),f(s['mean_B_minus_A_C']))
        for x,title in zip(cols,items):
            txt(x,yy,title,17,anchor='start' if x==50 else 'end',bold=600 if x in (50,519) else 400)
        line(48,yy+12,992,yy+12)
    txt(48,709,'每段等宽，段内按实际时长线性映射。均差采用 B−A；两种均差均仅计共同覆盖。',15)
    return ''.join(root)+'</g></svg>\n'
