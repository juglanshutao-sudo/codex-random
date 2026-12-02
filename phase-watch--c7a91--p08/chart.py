"""Produce a standalone, deterministic two-cycle scientific SVG."""
from html import escape
from fractions import Fraction as F


def chart(target, basis, epoch, period, bands, groups, arcs):
    width, left, right = 900, 86, 865
    top, panel = 115, 172
    height = top + panel*len(bands) + 46
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title desc">',
           f'<title id="title">{escape(target)} · folded photometry</title>',
           '<desc id="desc">Two cycles for display. Smaller magnitudes appear at the top. Each band has a separate magnitude scale. Pale shading marks its widest empty phase arc. Open down-triangles mark fainter-than limits.</desc>',
           '<style>text{font:13px system-ui,sans-serif;fill:#213540}.head{font-size:23px;font-weight:650}.band{font-size:15px;font-weight:650}.meta{fill:#455c66}.tick{font:11px monospace;fill:#435760}</style>',
           '<rect width="100%" height="100%" fill="white"/>']
    def label(x,y,value,cls="",anchor="start"):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" class="{cls}" text-anchor="{anchor}">{escape(str(value))}</text>')
    def line(x1,y1,x2,y2,color):
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}"/>')
    def x(phase):
        return left+float(phase)*(right-left)/2
    label(left,34,target+"  /  Phase coverage","head")
    label(left,56,f"{basis} epoch {epoch}     Period {period} d     Two cycles shown","meta")
    label(left,78,"Shade = largest detection gap     ● detection ± error     ▽ fainter-than limit     Separate magnitude scales","meta")
    for i,band in enumerate(bands):
        y0 = top+i*panel
        y1 = y0+126
        rows = groups[band]
        detected = sum(not row.limit for row,_,_ in rows)
        label(left,y0-8,f"{band}    {detected} detections   ·   {len(rows)-detected} limits","band")
        out.append(f'<rect x="{left}" y="{y0}" width="{right-left}" height="{y1-y0}" fill="#f6f8f8"/>')
        for arc in arcs[band]:
            for c in (-1,0,1):
                lo=max(0,arc.start+c)
                hi=min(2,arc.start+arc.width+c)
                if hi>lo:
                    out.append(f'<rect x="{x(lo):.2f}" y="{y0}" width="{x(hi)-x(lo):.2f}" height="{y1-y0}" fill="#f6ddb3"/>')
        # Independent y scale per filter; include the full reported uncertainty.
        low = min((row.magnitude-(row.error or 0) for row,_,_ in rows),default=F(0))
        high = max((row.magnitude+(row.error or 0) for row,_,_ in rows),default=F(1))
        pad = max((high-low)*F(8,100),F(2,100))
        low,high = low-pad,high+pad
        def y(value):
            return y0+float((value-low)/(high-low))*(y1-y0)
        if rows:
            for value in (low,(low+high)/2,high):
                line(left,y(value),right,y(value),"#d7e0e1")
                label(left-6,y(value)+4,f"{float(value):.2f}","tick","end")
        else:
            label(left+16,y0+44,"No measurements in this band","meta")
        for k in range(9):
            px=x(k/4)
            line(px,y0,px,y1,"#829498" if k==4 else "#d1dadd")
            if i==len(bands)-1:
                label(px,y1+16,f"{k/4:g}","tick","middle")
        for row,cycle,phase in rows:
            for offset in (0,1):
                px,py=x(phase+offset),y(row.magnitude)
                out.append(f'<g data-line="{row.line}" data-cycle-copy="{offset}"><title>Line {row.line}, cycle {cycle}, {row.date_type} {escape(row.raw_date)}</title>')
                if row.limit:
                    out.append(f'<path d="M{px-4:.2f},{py-3:.2f} h8 l-4,7 z" fill="white" stroke="#9d4721"/>')
                else:
                    if row.error:
                        a,b=y(row.magnitude-row.error),y(row.magnitude+row.error)
                        line(px,a,px,b,"#20717b")
                        line(px-2,a,px+2,a,"#20717b")
                        line(px-2,b,px+2,b,"#20717b")
                    out.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="2.6" fill="#165f70"/>')
                out.append("</g>")
    label((left+right)/2,height-21,"Phase (cycles)","meta","middle")
    out.append("</svg>")
    return "\n".join(out)+"\n"
