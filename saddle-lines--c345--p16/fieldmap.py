"""Render a static SVG plate directly from the exact coordinates and witnesses."""
from decimal import Decimal, Inexact, localcontext
from fractions import Fraction
from html import escape
import math
from textwrap import wrap

PALETTE = ["#006a65", "#bd3c29", "#524599", "#86640f", "#30618a"]


def exact_origin(value):
    # Grid JSON uses terminating decimals. A Python caller may supply a
    # nonterminating Fraction, for which its numerator/denominator is exact.
    with localcontext() as ctx:
        ctx.clear_flags()
        ctx.prec = value.numerator.bit_length() + value.denominator.bit_length() + 2
        decimal = Decimal(value.numerator) / Decimal(value.denominator)
        if ctx.flags[Inexact]:
            return str(value)
        return str(decimal.normalize()).lower()


def axis_ticks(values, limit, extent, horizontal):
    chosen = values[::max(1, math.ceil(len(values)/limit))]
    absolute = [(v, f"{float(v):.4g}") for v in chosen]
    if len({label for _, label in absolute}) == len(chosen):
        return absolute, None

    if chosen[-1] != values[-1]:
        chosen.append(values[-1])
    origin = values[0]
    visible = []
    last_end = -math.inf
    used = set()
    for v in chosen:
        delta = v-origin
        with localcontext() as ctx:
            ctx.prec = 4
            amount = Decimal(delta.numerator)/Decimal(delta.denominator)
            label = f"+{amount:.4g}" if delta else "0"
        position = float(delta/(values[-1]-origin))*extent
        radius = 4*len(label) + 3 if horizontal else 8
        if position-radius >= last_end and label not in used:
            visible.append((v, label))
            used.add(label)
            last_end = position+radius
    return visible, exact_origin(origin)


def render(grid, lines, report):
    width = 1000
    levels = report["levels"]
    height = max(620, 278+60*len(levels))
    left, right, bottom, top = 72, 693, height-80, 126
    x0, x1 = grid.x[0], grid.x[-1]
    y0, y1 = grid.y[0], grid.y[-1]
    # Preserve aspect ratio; center the drawing within its panel.
    scale = min(Fraction(right-left)/(x1-x0), Fraction(bottom-top)/(y1-y0))
    plot_w, plot_h = float(scale*(x1-x0)), float(scale*(y1-y0))
    xbase, ybase = (left+right-plot_w)/2, (top+bottom+plot_h)/2

    def xy(x, y):
        return (xbase+float((x-x0)*scale), ybase-float((y-y0)*scale))

    xticks, xorigin = axis_ticks(grid.x, 9, plot_w, True)
    yticks, yorigin = axis_ticks(grid.y, 8, plot_h, False)
    notes = []
    for axis, origin in (("X", xorigin), ("Y", yorigin)):
        if origin is not None:
            notes.extend(wrap(f"{axis} origin = {origin}  (ticks show offsets)", width=100,
                              break_on_hyphens=False))
    svg_height = height + 20*len(notes)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {svg_height}" role="img">',
           '<title>Saddle lines | Contour field plate</title>',
           '<desc>Scalar cells, traced contours, saddle witnesses and path counts by level.</desc>',
           '<style>text{font-family:system-ui,sans-serif;fill:#172f33}.mono{font-family:monospace}.title{font-family:Georgia,serif;font-weight:bold}</style>',
           f'<rect width="100%" height="100%" fill="#fbfaf6"/>']

    def label(x,y,s,size,klass="",anchor="start"):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" class="{klass}" text-anchor="{anchor}">{escape(str(s))}</text>')

    label(54,45,"TERRAIN STUDIES     /     SCALAR GRID",13,"mono")
    label(54,88,"Saddle lines",43,"title")
    label(949,81,f"{len(grid.x)} × {len(grid.y)} nodes",16,"mono","end")
    svg.append('<path d="M54 101H950" stroke="#93a29d"/>')
    values = [v for row in grid.z for v in row if v is not None]
    lo, hi = (min(values),max(values)) if values else (0,1)
    for r in range(len(grid.y)-1):
        for c in range(len(grid.x)-1):
            corners = [grid.z[j][i] for j in (r,r+1) for i in (c,c+1)]
            x,y = xy(grid.x[c],grid.y[r+1])
            xend,yend = xy(grid.x[c+1],grid.y[r])
            fill = "#a9aba7"
            if None not in corners:
                t = float((sum(corners)/4-lo)/(hi-lo)) if hi > lo else .5
                fill = "rgb("+",".join(str(round(a+t*(b-a))) for a,b in zip((225,234,227),(244,213,151)))+")"
            svg.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{xend-x:.3f}" height="{yend-y:.3f}" stroke="#fbfaf6" fill="{fill}"/>')
    for value, text in xticks:
        label(xy(value,y0)[0],ybase+23,text,12,"mono","middle")
    for value, text in yticks:
        label(xbase-12,xy(x0,value)[1]+5,text,12,"mono","end")

    label(737,150,"Level register",25,"title")
    label(737,175,"Threshold  /  traced paths",13)
    marked = {}
    for i, level in enumerate(levels):
        color = PALETTE[i%len(PALETTE)]
        paths = [f for f in lines["features"] if f["id"].startswith(f"L{i}-")]
        y = 215+60*i
        svg.append(f'<path d="M738 {y-6}h26" stroke="{color}" stroke-width="4"/>')
        label(777,y,f"{float(Fraction(level['level_exact'])):.5g}",18,"mono")
        rings = sum(f["properties"]["closed"] for f in paths)
        label(777,y+20,f"{len(paths)-rings} open   ·   {rings} closed",13)
        for feature in paths:
            pts = [xy(a,b) for a,b in feature["geometry"]["coordinates"]]
            points = " ".join(f"{x:.3f},{y:.3f}" for x,y in pts)
            svg.append(f'<polyline fill="none" stroke="{color}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" points="{points}"/>')
        for cell in level["cells"]:
            if "saddle" in cell:
                marked[tuple(cell["rc"])] = cell["saddle"]["xy"]
    for a,b in marked.values():
        x,y = xy(a,b)
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" stroke="#263731" stroke-width="2" fill="#fbfaf6"/>')
    label(737,height-130,"○   Bilinear saddle",16)
    label(737,height-102,"Tint shows cell mean",13)
    for row, note in enumerate(notes):
        label(54,height-27+20*row,note,13,"mono")
    label(54,svg_height-27,"MARCHING SQUARES   /   EDGE-KEY STITCHING",12,"mono")
    svg.append('</svg>')
    return "\n".join(svg)+"\n"
