"""Offline semilog curve with an observation key back to the original CSV."""
from html import escape
from math import log10


def curve_svg(sample, points):
    fit = sample['fit']
    counts = [r['n'] for r in points]
    low, high = min(counts + [25]), max(counts + [25])
    xmin, xmax = log10(low)-0.04, log10(high)+0.04
    values = [r['moisture_pct'] for r in points]
    if fit:
        values += [fit['intercept']+fit['slope']*log10(n) for n in (low,high)]
    pad = max(0.4,0.15*(max(values)-min(values)))
    ymin,ymax = min(values)-pad,max(values)+pad

    def x(n):
        return 95+565*(log10(n)-xmin)/(xmax-xmin)

    def y(v):
        return 358-228*(v-ymin)/(ymax-ymin)

    def line(x1,y1,x2,y2,color,width=1,dash=''):
        return (f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def txt(px,py,value,size=14,color='#203431',anchor='start'):
        return (f'<text x="{px:.2f}" y="{py:.2f}" font-size="{size}" text-anchor="{anchor}" '
                f'fill="{color}">{escape(str(value))}</text>')

    result = sample['ll_pct']
    reversal = next((i for i in sample['issues'] if i['code']=='MOISTURE_REVERSAL'), None)
    flagged = set(reversal['lines']) if reversal else set()
    height = 475 + 26*len(points) + (35 if reversal else 0)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 {height}" role="img" font-family="system-ui,sans-serif">',
           '<title>Liquid limit flow curve · '+escape(sample['sample'])+'</title>',
           '<desc>Measured water content against logarithmic blow count. Observations are listed below the plot.</desc>',
           f'<rect width="720" height="{height}" fill="#faf8f1"/>',
           txt(42,45,'Liquid limit · Flow curve',27),txt(42,75,'Sample '+sample['sample'][:50],16),
           txt(675,45,f'{result:.2f}% at 25 blows' if result is not None else 'LL held for review',17,'#22695e','end'),
           txt(42,110,'Water content (% of dry soil mass)',13)]
    for k in range(6):
        v = ymin+k*(ymax-ymin)/5
        svg.extend([line(95,y(v),660,y(v),'#d6d7cf'),txt(86,y(v)+4,f'{v:.2f}',11,anchor='end')])
    ticks = (1,2,5,10,15,20,30,35,40,50,75,100,250,500,1000,10000,100000,1000000)
    shown = [25]
    for n in ticks:
        if xmin <= log10(n) <= xmax and all(abs(x(n)-x(m)) >= 30 for m in shown):
            shown.append(n)
    for n in shown:
        color = '#85603e' if n==25 else '#d6d7cf'
        svg.extend([line(x(n),130,x(n),358,color,dash='4 4' if n==25 else ''),txt(x(n),379,n,12,anchor='middle')])
    svg.append(txt(375,405,'Groove closure · number of blows (log₁₀ scale)',14,anchor='middle'))
    if fit:
        def fit_y(n):
            return y(fit['intercept'] + fit['slope']*log10(n))
        n1,n2 = min(counts),max(counts)
        svg.append(line(x(n1),fit_y(n1),x(n2),fit_y(n2),'#23685d',2.5))
        if 25 < n1 or 25 > n2:
            end = n1 if 25 < n1 else n2
            svg.append(line(x(25),fit_y(25),x(end),fit_y(end),'#a86435',2,'4 4'))
        svg.append(f'<circle cx="{x(25):.2f}" cy="{fit_y(25):.2f}" r="6" fill="#faf8f1" stroke="#875736" stroke-width="2"/>')
    for idx,r in enumerate(points):
        px,py = x(r['n']),y(r['moisture_pct'])
        if r['line'] in flagged:
            svg.append(f'<rect x="{px-7:.2f}" y="{py-7:.2f}" width="14" height="14" fill="none" stroke="#a2492e" stroke-width="2"/>')
        svg.extend([f'<circle cx="{px:.2f}" cy="{py:.2f}" r="4.5" fill="#17443c"><title>Line {r["line"]}, tin {escape(r["tin"])}</title></circle>',
                    txt(48,475+26*idx,f'Line {r["line"]} · Tin {r["tin"][:32]}',13),
                    txt(390,475+26*idx,f'{r["n"]} blows',13),
                    txt(650,475+26*idx,f'{r["moisture_pct"]:.4f}%',13,anchor='end')])
    if reversal:
        a,b = reversal['lines']
        svg.append(txt(48,height-18,f'□ Recheck lines {a} and {b} · moisture rises {reversal["increase_pp"]:.2f} pp',14,'#933d25'))
    svg.extend([line(42,426,675,426,'#adb6ac'),txt(48,449,'Measured tins',15),'</svg>'])
    return '\n'.join(svg)+'\n'
