"""Render exact event plateaus as a portable static SVG. Coordinates alone are rounded."""
from fractions import Fraction
from html import escape
from relay import baseline


def draw(path, events, endpoints, relays):
    points = [(Fraction(e["field"]), Fraction(e["M"])) for e in events]
    xmin, xmax = min(p[0] for p in points), max(p[0] for p in points)
    if xmax == xmin:
        xmin -= 1
        xmax += 1
    amplitude = sum(r.weight for r in relays)
    x = lambda h: 92 + 566 * float((h - xmin) / (xmax - xmin))
    y = lambda m: 130 + 300 * float((amplitude - m) / (2 * amplitude))
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="550" viewBox="0 0 960 550" role="img" aria-labelledby="title desc">',
             '<title id="title">Field history and exact hysteresis loop</title><desc id="desc">Arrows track direction; plateaus connect instantaneous switching events. The small panel shows the input field at each endpoint.</desc>',
             '<rect width="960" height="550" fill="#f9f8f3"/>',
             '<g font-family="DejaVu Sans, sans-serif" fill="#212c33">']
    def label(px, py, value, size=15, **attributes):
        attrs = " ".join(f'{k.replace("_","-")}="{v}"' for k, v in attributes.items())
        lines.append(f'<text x="{px:.2f}" y="{py:.2f}" font-size="{size}" {attrs}>{escape(str(value))}</text>')

    def line(a, b, c, d, color, width=1, dash=None):
        attr = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(f'<path d="M{a:.2f},{b:.2f} L{c:.2f},{d:.2f}" fill="none" stroke="{color}" stroke-width="{width}"{attr}/>')

    label(44, 57, "Memory under a reversing field", 33, font_weight="600")
    label(45, 86, f"{len(relays)} independent relays   /   {len(endpoints)} drive endpoints", 16)
    for m in [-amplitude, 0, amplitude]:
        line(92,y(m),658,y(m),"#d7d8d1")
        label(78,y(m)+5,str(m),14,text_anchor="end")
    for i in range(5):
        h = xmin + (xmax-xmin)*i/4
        line(x(h),130,x(h),430,"#dedfd8")
        label(x(h),452,str(Fraction(h).limit_denominator()),13,text_anchor="middle")
    label(49,116,"M",16,font_weight="bold")
    label(373,484,"Applied field  H",16,text_anchor="middle")
    edges = sorted({xmin, xmax} | {k for r in relays for k in (r.beta, r.alpha) if xmin < k < xmax})
    previous_y = None
    for lo, hi in zip(edges, edges[1:]):
        at_y = y(baseline(relays,(lo+hi)/2))
        line(x(lo),at_y,x(hi),at_y,"#686d69",2,"4 5")
        if previous_y is not None:
            line(x(lo),previous_y,x(lo),at_y,"#686d69",2,"4 5")
        previous_y = at_y
    palette = {"up":"#14687c","down":"#b24a27"}
    for idx in range(1, len(points)):
        h0,m0 = points[idx-1]
        h1,m1 = points[idx]
        direction = events[idx]["direction"]
        if direction == "hold":
            continue
        color = palette[direction]
        line(x(h0),y(m0),x(h1),y(m0),color,2.7)
        line(x(h1),y(m0),x(h1),y(m1),color,2.7)
        if abs(x(h1)-x(h0)) > 42:
            mid = (x(h0)+x(h1))/2
            sign = 1 if direction=="up" else -1
            for offset in (-3.6,3.6):
                line(mid-6*sign,y(m0)+offset,mid,y(m0),color,1.8)
    line(690,110,690,480,"#cbcfc9")
    label(721,142,"Applied drive",19,font_weight="600")
    label(721,168,"Field at each endpoint",14)
    n = len(endpoints)
    sx = lambda i: 730 + 180*i/max(1,n-1)
    sy = lambda e: 202 + 115*float((xmax-Fraction(e["field"]))/(xmax-xmin))
    for level, py in [(xmax,202),(xmin,317)]:
        line(730,py,910,py,"#d7d8d1")
        label(920,py+4,level,12)
    for i,e in enumerate(endpoints):
        if i:
            line(sx(i-1),sy(endpoints[i-1]),sx(i),sy(e),"#373e4d",1.8)
        if n <= 60:
            lines.append(f'<circle cx="{sx(i):.2f}" cy="{sy(e):.2f}" r="2.8" fill="#373e4d"/>')
    label(730,341,"0",13)
    label(910,341,n-1,13,text_anchor="end")
    label(820,341,"step",13,text_anchor="middle")
    for j, (word,color,dash) in enumerate([("Rising field",palette["up"],None),
                                            ("Falling field",palette["down"],None),
                                            ("Major-loop midpoint","#686d69","4 5")]):
        py = 382+j*33
        line(720,py,756,py,color,2.7,dash)
        label(767,py+5,word,14)
    label(45,523,"Horizontal motion accumulates the integral. Vertical jumps have zero field width.",14)
    lines.extend(["</g>","</svg>"])
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")
