"""Orthographic proof sheet and paginated cutting schedule. No GUI dependency."""
from html import escape
from itertools import groupby
from math import hypot

INK = "#173733"
ACCENT = "#14675a"
PALETTE = ["#e1e8e3", "#c6dfd5", "#c1d5d8", "#e1d9bc", "#afcfc0", "#cddddd"]


def measurement(value, decimals):
    """Preserve small nonzero values and bound the width of huge magnitudes."""
    if value and (abs(value) < 10**(1-decimals) or abs(value) >= 1e7):
        return format(value, ".6g")
    return format(value, f".{decimals}f")


def txt(x, y, value, size=16, extra="", fill=INK):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>'
            f'{escape(str(value))}</text>')


def line(x, y, xx, yy, color="#a7b6ac", width=1):
    return f'<path d="M{x},{y} L{xx},{yy}" stroke="{color}" stroke-width="{width}" fill="none"/>'


def project(p, side):
    x, y, z = p
    return {"crown": (x,-y), "pavilion": (-x,-y), "front": (x,-z)}[side]


def badge(tag):
    if tag.startswith("F"):
        return str(int(tag[1:]))
    return tag[6:] + tag[5]


def fixed(value, decimals):
    return format(value, f".{decimals}f")


def legacy_cut_rows(groups):
    svg = []
    for i, (k, seq) in enumerate(groups[:5]):
        y = 531+i*33
        n = f'{seq[0]["step"]:02d}' if len(seq)==1 else f'{seq[0]["step"]:02d}–{seq[-1]["step"]:02d}'
        label = seq[0]["tier_name"]
        if len(label) > 21:
            label = label[:20]+"…"
        svg.extend([line(580,y+10,1080,y+10),txt(581,y,n,16,'font-weight="bold"',ACCENT),
                    txt(670,y,label,16),txt(1080,y,f'{seq[0]["side"]}   {seq[0]["angle_deg"]:g}°',15,'text-anchor="end"')])
    if len(groups)>5:
        svg.append(txt(580,706,"Additional tiers appear in the cutting schedule.",14))
    return svg


def cut_rows(groups):
    svg = []
    for i, (k, seq) in enumerate(groups[:5]):
        y = 524+i*39
        n = f'{seq[0]["step"]:02d}' if len(seq)==1 else f'{seq[0]["step"]:02d}–{seq[-1]["step"]:02d}'
        label = seq[0]["tier_name"]
        if len(label) > 21:
            label = label[:20]+"…"
        indices = ", ".join(str(step["index"]) for step in seq)
        if len(indices) > 40:
            indices = f'{len(seq)} entries (see schedule)'
        offsets = {step["offset_mm"] for step in seq}
        offset = f'{measurement(seq[0]["offset_mm"],4)} mm' if len(offsets) == 1 else "see schedule"
        svg.extend([line(580,y+20,1080,y+20),txt(581,y,n,15,'font-weight="bold"',ACCENT),
                    txt(670,y,label,15),txt(1080,y,f'{seq[0]["side"]}   {seq[0]["angle_deg"]:g}°',14,'text-anchor="end"'),
                    txt(581,y+15,f'Index  {indices}',12),txt(1080,y+15,f'Offset  {offset}',12,'text-anchor="end"')])
    if len(groups)>5:
        svg.append(txt(580,716,"Additional tiers appear in the cutting schedule.",13))
    return svg


def sheet(r):
    legacy = r["format"] == "facet-ledger/1"
    fmt = fixed if legacy else measurement
    title_budget = 1230 if legacy else 870
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" '
           'viewBox="0 0 1120 792" font-family="DejaVu Sans,sans-serif">',
           '<title>Facet Ledger — '+escape(r["title"])+'</title>',
           '<rect width="1120" height="792" fill="#faf9f3"/>',
           txt(40,45,"FACET LEDGER",17,'font-weight="bold" letter-spacing="3"',ACCENT),
           txt(1080,45,"ORTHOGRAPHIC PROOF   /   mm",15,'text-anchor="end"'),
           line(40,62,1080,62,INK,2),
           txt(40,116,r["title"],min(44,title_budget/max(len(r["title"]),1)),
               'font-family="DejaVu Serif,serif"'),
           txt(40,153,"  ×  ".join(fmt(a,2) for a in r["spans_mm"])+" mm   ·   finished X, Y, Z",18),
           txt(1080,153,f'{fmt(r["final_volume_mm3"],2)} mm³   /   {fmt(100*r["final_volume_mm3"]/r["initial_volume_mm3"],1)}% yield',
               18,'text-anchor="end"',ACCENT),line(40,172,1080,172),
           line(555,182,555,723),line(40,465,1080,465)]
    steps = {s["label"]:s for s in r["steps"]}
    pts = [p for f in r["facets"].values() for p in f["xyz_mm"]]
    for side, caption, axis, x, y, w, h in (
        ("crown", "Crown", "from +Z  /  +Y up",40,178,490,280),
        ("pavilion", "Pavilion", "from −Z  /  +Y up",580,178,500,280),
        ("front", "Front", "from −Y  /  +Z up",40,470,490,245)):
        svg.extend([txt(x,y+28,caption,25,'font-family="DejaVu Serif,serif"'),
                    txt(x+w,y+26,axis,14,'text-anchor="end"',ACCENT)])
        if not pts:
            svg.append(txt(x+w/2,y+h/2,"Empty solid",20,'text-anchor="middle"'))
            continue
        xx, yy = zip(*(project(p, side) for p in pts))
        scale = min((w-42)/max(max(xx)-min(xx),1e-20),(h-58)/max(max(yy)-min(yy),1e-20))
        cx, cy = (max(xx)+min(xx))/2,(max(yy)+min(yy))/2
        labels = []
        for tag, f in r["facets"].items():
            a,b,c = f["normal"]
            if {"crown":c,"pavilion":-c,"front":-b}[side] <= 1e-9:
                continue
            poly = []
            for px, py in map(lambda p:project(p, side), f["xyz_mm"]):
                poly.append((x+w/2+(px-cx)*scale,y+(h+38)/2+(py-cy)*scale))
            coords = " ".join(f"{u:.4f},{v:.4f}" for u,v in poly)
            s = steps.get(tag)
            tier = s["tier"] if s else 0
            color = PALETTE[tier%len(PALETTE)]
            svg.append(f'<polygon data-face="{tag}" points="{coords}" fill="{color}" '
                       f'stroke="{INK}" stroke-width="1.25" stroke-linejoin="round"><title>{tag}'
                       + (f' · {escape(s["tier_name"])} · index {s["index"]}' if s else "")+'</title></polygon>')
            # A face is convex. A centered disk fits if it clears each projected edge.
            u = sum(p[0] for p in poly)/len(poly)
            v = sum(p[1] for p in poly)/len(poly)
            clearance = min(abs((bx-ax)*(ay-v)-(ax-u)*(by-ay))/max(hypot(bx-ax,by-ay),1e-20)
                            for (ax,ay),(bx,by) in zip(poly,poly[1:]+poly[:1]))
            mark = badge(tag)
            if clearance >= max(6,3.5*len(mark)):
                labels.append(txt(round(u,2),round(v+4,2),mark,12,'text-anchor="middle" font-weight="bold"'))
        svg.extend(labels)
    svg.extend([txt(580,498,"Cut key",25,'font-family="DejaVu Serif,serif"'),
                txt(1080,496,f'{r["gear"]}-tooth gear',15,'text-anchor="end"',ACCENT)])
    groups = [(k,list(g)) for k,g in groupby(r["steps"],key=lambda s:s["tier"])]
    svg.extend(legacy_cut_rows(groups) if legacy else cut_rows(groups))
    svg.extend([line(40,730,1080,730,INK,2),
                txt(40,757,"Numbers identify cutting steps. Narrow faces remain unmarked.",15),
                txt(1080,757,"Independently fitted views   /   dimensions in mm",14,'text-anchor="end"',ACCENT),"</svg>"])
    return "".join(svg)


def schedule(r, svg):
    legacy = r["format"] == "facet-ledger/1"
    fmt = fixed if legacy else measurement
    heading_wrap = "" if legacy else ";overflow-wrap:anywhere"
    print_spacing = "" if legacy else "td,th{padding:.26em .5em}"
    rows = []
    for s in r["steps"]:
        gone = ", ".join(s["erased"]) or "—"
        rows.append(f'<tr><td>{s["label"]}</td><td>{escape(s["tier_name"])}<br>{s["side"]}</td>'
                    f'<td>{s["angle_deg"]:g}°</td><td>{s["index"]}</td><td>{fmt(s["offset_mm"],4)}</td>'
                    f'<td>{s["event"]}</td><td>{fmt(s["volume_mm3"],4)}</td><td>{gone}</td></tr>')
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(r["title"])} · Facet Ledger</title>
<style>
*{{box-sizing:border-box}}body{{margin:0 auto;max-width:1120px;color:#173733;background:#faf9f3;font:16px/1.45 system-ui,sans-serif}}
svg{{display:block;width:100%;height:auto}}main{{padding:2em}}h1{{font-family:Georgia,serif;font-weight:400{heading_wrap}}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}td,th{{text-align:left;padding:.4em .5em;border-bottom:1px solid #bbc7bd}}th{{color:#14675a}}.scroll{{overflow-x:auto}}
@page{{size:A4 landscape;margin:12mm}}@media print{{body{{background:white;max-width:none;font-size:10pt}}svg{{width:100%;height:178mm;break-after:page}}main{{padding:0}}thead{{display:table-header-group}}{print_spacing}tr{{break-inside:avoid}}.scroll{{overflow:visible}}}}
</style>{svg}<main><h1>{escape(r["title"])} · Cutting schedule</h1>
<p>Retain n · p ≤ offset. The blank is centered at the origin. Angles are between the lap plane and the horizontal.
Index zero faces +Y. Looking at the selected side with +Y up, indices run clockwise. Offsets are signed perpendicular distances in mm.</p>
<div class="scroll"><table><thead><tr><th>Face</th><th>Tier / side</th><th>Angle</th><th>Index</th><th>Offset mm</th><th>Event</th><th>Left mm³</th><th>Erased</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div></main></html>'''
