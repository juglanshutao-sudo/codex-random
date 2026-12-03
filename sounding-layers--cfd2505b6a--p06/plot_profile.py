"""Produce an independent, offline scientific SVG from the evidence report."""
from html import escape
import math
from pathlib import Path


def step_for(span, wanted):
    scale = 10 ** math.floor(math.log10(max(span / wanted, 0.001)))
    return next(v*scale for v in [1,2,2.5,5,10] if v*scale >= span / wanted)


def write_svg(path, report, top):
    points = [p for p in report["observations"] if not p["issues"] and (top is None or p["z_m"] <= top)]
    if not points:
        raise ValueError("绘图区内无有效高度与温度配对")
    low_z, high_z = min(p["z_m"] for p in points), max(p["z_m"] for p in points)
    high_z = top if top is not None else high_z
    dy = step_for(max(high_z-low_z, 10), 6)
    z_min = math.floor(low_z/dy)*dy
    z_max = high_z if top is not None else math.ceil(high_z/dy)*dy
    if z_max <= z_min:
        z_min -= dy
    low_t, high_t = min(p["t10"] for p in points)/10, max(p["t10"] for p in points)/10
    dx = step_for(max(high_t-low_t, 1), 6)
    t_min, t_max = math.floor((low_t-.2)/dx)*dx, math.ceil((high_t+.2)/dx)*dx
    left, right, upper, lower = 87, 561, 142, 496
    dark, faint, orange, teal = "#172b32", "#52676e", "#aa3f20", "#176779"
    def xy(p):
        return (left+(p["t10"]/10-t_min)*(right-left)/(t_max-t_min),
                lower-(p["z_m"]-z_min)*(lower-upper)/(z_max-z_min))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 580" width="850" height="580" role="img" aria-labelledby="title desc">',
           '<title id="title">Observed temperature profile and warming layers</title>',
           '<desc id="desc">Temperature versus geopotential height above mean sea level. Dark orange segments are accepted inversions. Each dot identifies an original observation.</desc>',
           '<style>text{font-family:system-ui,sans-serif} .num{font-family:monospace}</style>',
           '<rect width="850" height="580" fill="#fbfaf6"/>']
    def label(x,y,words,size=13,color=dark,style=""):
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" font-size="{size}" {style}>{escape(str(words))}</text>')
    def line(x1,y1,x2,y2,color,width, dashed=False):
        dash = ' stroke-dasharray="4 2"' if dashed else ''
        svg.append(f'<path d="M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"{dash}/>')
    h = report["hour"]
    utc = f"{h:02d} UTC" if h != 99 else "hour unknown"
    label(31,36,"UPPER-AIR OBSERVATIONS     /     IGRA 2.2",12,teal,'font-weight="700" letter-spacing="2"')
    label(31,76,"Temperature with height",32,dark,'font-family="serif" font-weight="650"')
    label(32,103,f"{report['station']}   ·   {report['date']}   ·   {utc}   ·   header line {report['header_line']}",15,faint)
    label(31,130,"Geopotential height (m MSL)",12)
    for j in range(math.floor((z_max-z_min)/dy)+1):
        value = z_min+j*dy
        y = lower-(value-z_min)*(lower-upper)/(z_max-z_min)
        line(left,y,right,y,"#d6ded9",1)
        label(left-8,y+4,f"{value:g}",12,faint,'text-anchor="end" class="num"')
    for j in range(round((t_max-t_min)/dx)+1):
        value = t_min+j*dx
        x = left+(value-t_min)*(right-left)/(t_max-t_min)
        line(x,upper,x,lower,"#e4e6dd",1)
        label(x,lower+19,f"{value:g}",12,faint,'text-anchor="middle" class="num"')
    label((left+right)/2,lower+44,"Air temperature (°C)",15,dark,'text-anchor="middle"')
    gaps = {g["line"] for g in report["gaps"]}
    rising = {n for layer in report["layers"] for n in range(layer["first_line"]+1,layer["last_line"]+1)}
    included = {n for layer in report["layers"] for bridge in layer.get("interlayers", [])
                for n in range(bridge["first_line"]+1, bridge["last_line"]+1)}
    for p,q in zip(points, points[1:]):
        if q["line"] == p["line"]+1 and q["line"] not in gaps:
            active = q["line"] in rising
            if q["line"] in included:
                line(*xy(p), *xy(q), "#6548a3", 3.4, dashed=True)
            else:
                line(*xy(p),*xy(q),orange if active else teal,3.4 if active else 1.8)
    for p in points:
        x,y=xy(p)
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.8" fill="{dark}" stroke="#fbfaf6" stroke-width=".8"><title>Line {p["line"]}: {p["z_m"]} m, {p["t10"]/10:.1f} °C</title></circle>')
    label(605,150,"Warming layers",19,dark,'font-weight="650"')
    # List only intervals with both endpoints in this height window.
    visible = [l for l in report["layers"] if l["base_m"] >= z_min and l["top_m"] <= z_max]
    label(605,173,f"{len(visible)} complete in view / {len(report['layers'])} total",12,faint)
    for i,l in enumerate(visible[:6]):
        y = 209+i*41
        line(605,y-6,616,y-6,orange,3)
        label(627,y,f"{l['base_m']}–{l['top_m']} m   +{l['rise_c']:.1f} °C",15,dark,'font-weight="600"')
        label(627,y+16,f"lines {l['first_line']}–{l['last_line']}" + ("   ·   surface" if l["surface"] else ""),12,faint)
    if len(visible) > 6:
        label(605,458,f"+ {len(visible)-6} more in the layer table",12,faint)
    label(605,487,"Local detection thresholds",12,faint)
    pars = report["parameters"]
    label(605,506,f"Rise ≥ {pars['min_rise_c']:g} °C   ·   depth ≥ {pars['min_depth_m']:g} m",13)
    label(605,525,f"Adjacent step ≤ {pars['max_gap_m']:g} m",13)
    if "interlayer_review" in report:
        limits = report["interlayer_review"]
        line(32,558,60,558,"#6548a3",3.4,dashed=True)
        label(70,563,f"Included observed interlayer: depth < {limits['depth_exclusive_m']:g} m, drop ≤ {limits['drop_inclusive_c']:g} °C. Gaps stay open.",13,faint)
    else:
        label(32,563,"Points are reported levels. Breaks preserve missing records and vertical discontinuities.",13,faint)
    svg.append("</svg>")
    Path(path).write_text("\n".join(svg)+"\n",encoding="utf-8")
