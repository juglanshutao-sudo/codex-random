"""Render the same validated graph as a hook-side sheet and a radial proof."""
from html import escape
import math


KEY = ("US terms. sc = one single crochet in the next stitch. inc = two sc in the next stitch. "
       "dec = sc2tog across the next two stitches. ( ... )*N repeats a group N times. "
       "sc*N works one sc in each of the next N stitches.")
METHOD = ("Work in a continuous spiral. Place a removable marker in the first stitch made in each round. "
          "After the last stitch you should be back at that marker. Move it up as you begin the next round.")


def shaping_rows(doc):
    for r in doc["rounds"]:
        stitches = iter(r["stitches"])
        for stitch in stitches:
            op = stitch["op"]
            if op not in ("inc", "dec"):
                continue
            children = [stitch["id"]]
            if op == "inc":
                children.append(next(stitches)["id"])
            source = stitch["source"]
            where = f"L{source['line']}:{source['col']}"
            if source["repeats"]:
                occurrence = " > ".join(f"{r['iteration']}/{r['of']}" for r in source["repeats"])
                where += " · " + occurrence
            yield (op, ", ".join(stitch["parents"]), ", ".join(children), where)


def worksheet(doc):
    lines = [doc["title"], "=" * len(doc["title"]), "", *doc["notes"], "", METHOD, "", KEY, ""]
    for r in doc["rounds"]:
        lines.append(f"[ ] R{r['round']:02}   {r['expression']}   |   count {len(r['stitches'])}")
    if doc["finish"]:
        lines.extend(["", doc["finish"]])
    proof = [" | ".join(row) for row in shaping_rows(doc)]
    if proof:
        lines.extend(["", "Shaping index", "Work | Old tops | New tops | Source and repeat", *proof])
    return "\n".join(lines) + "\n"


def chart_svg(doc):
    rounds = doc["rounds"]
    step = 42
    scale = max(step * len(rounds) + 25, 110)
    width = 2*scale + 40
    cx, cy = width/2, scale + 30
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {2*scale+64}" role="img">',
         f'<title>{escape(doc["title"])} — parent stitch map</title>',
         '<desc>Read from the center out. First stitches line up at twelve. Follow each ring counterclockwise. '
         'Thin spokes link each new stitch to its parent or parents.</desc>',
         '<style>text{font-family:sans-serif;fill:#173a39}.guide{fill:none;stroke:#bbc7c1;stroke-dasharray:2 4}'
         '.link{stroke:#708b83;stroke-width:1.3}</style>']
    points = {}
    for r in rounds:
        radius = step * r["round"]
        p.append(f'<circle class="guide" cx="{cx}" cy="{cy}" r="{radius}"/>')
        for j,s in enumerate(r["stitches"]):
            angle = -math.pi/2 - math.tau*j/len(r["stitches"])
            x,y = cx+radius*math.cos(angle), cy+radius*math.sin(angle)
            points[s["id"]] = (x,y)
            for parent in s["parents"]:
                px,py = points[parent]
                p.append(f'<line class="link" x1="{px:.2f}" y1="{py:.2f}" x2="{x:.2f}" y2="{y:.2f}"/>')
    p.append(f'<text x="{cx}" y="18" text-anchor="middle" font-size="13">FIRST STITCH ↓</text>')
    p.append(f'<text x="{cx}" y="{cy+3}" text-anchor="middle" font-size="10">RING</text>')
    for r in rounds:
        for j,s in enumerate(r["stitches"]):
            x,y = points[s["id"]]
            size = min(7, math.pi*step*r["round"]/len(r["stitches"])*0.67)
            glyph = {"ring":"×","sc":"×","inc":"+","dec":"−"}[s["op"]]
            p.append(f'<g><title>{s["id"]} {s["op"]}, parents {", ".join(s["parents"]) or "ring"}</title>'
                     f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{size:.2f}" fill="white" '
                     f'stroke="{("#9c481f" if j == 0 else "#345d57")}"/>'
                     f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="middle" dy=".34em" '
                     f'font-size="{size*1.8:.2f}">{glyph}</text></g>')
    for r in rounds:
        # Space checkpoints farther apart on denser rings.
        radius = step * r["round"]
        count = len(r["stitches"])
        interval = max(5, 5 * math.ceil(24 * count / (5 * math.tau * radius)))
        for j in range(0, count, interval):
            stitch = r["stitches"][j]
            x,y = points[stitch["id"]]
            angle = -math.pi/2 - math.tau*j/count
            distance = 16
            label = f"R{r['round']}" if j == 0 else str(j+1)
            px,py = x + distance*math.cos(angle), y + distance*math.sin(angle)
            p.append(f'<text x="{px:.2f}" y="{py:.2f}" text-anchor="middle" dy=".35em" '
                     f'font-size="12" font-weight="bold" stroke="white" stroke-width="4" '
                     f'paint-order="stroke">{label}</text>')
    return "\n".join([*p, "</svg>"]) + "\n"


def print_html(doc, chart):
    rows = "".join(f'<tr><td>□ &nbsp; R{r["round"]:02}</td><td>{escape(r["expression"])}</td>'
                   f'<td>{len(r["stitches"])}</td></tr>' for r in doc["rounds"])
    notes = "".join(f'<p>{escape(n)}</p>' for n in doc["notes"])
    proof_rows = "".join("<tr>" + "".join(f"<td>{escape(value)}</td>" for value in row) + "</tr>"
                         for row in shaping_rows(doc))
    proof = ""
    if proof_rows:
        proof = (f"<section><h2>Shaping index</h2><p>Each row gives one increase or decrease. "
                 "Read 4.17 as round 4, stitch 17. Source gives line and column, followed by "
                 "the repeat occurrence from outermost to innermost.</p>"
                 "<table><thead><tr><th>Work</th><th>Old tops</th><th>New tops</th><th>Source · repeat</th>"
                 f"</tr></thead><tbody>{proof_rows}</tbody></table></section>")
    title = escape(doc["title"])
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | Stitchround</title>
<style>
*{{box-sizing:border-box}}body{{margin:2rem auto;padding:0 1.2rem;max-width:48rem;background:#faf8f2;color:#1b3836;font:16px/1.45 system-ui,sans-serif}}
h1,h2{{font-family:Georgia,serif;line-height:1.08}}h1{{font-size:2.8rem;margin:.45em 0 .25em}}h2{{font-size:1.7rem}}
header,section{{border-top:2px solid #24504b}}small{{letter-spacing:.16em;font-weight:bold;font-size:.72rem}}
header small{{display:block;margin-top:1rem}}table{{border-collapse:collapse;width:100%;margin:1rem 0}}th,td{{text-align:left;border-bottom:1px solid #aabcb0;padding:.48rem}}
td:first-child,td:last-child{{white-space:nowrap}}section{{margin-top:2rem}}svg{{display:block;max-width:100%;width:min(100%,36rem);margin:auto}}
@page{{size:auto;margin:16mm}}@media print{{body{{margin:0;padding:0;background:white;font-size:10pt}}section{{break-before:page;margin-top:0}}svg{{max-height:180mm}}tr{{break-inside:avoid}}}}
</style><header><small>STITCHROUND / WORKING COPY</small><h1>{title}</h1></header>{notes}
<p>{METHOD}</p><p>{KEY}</p><table><thead><tr><th>Done</th><th>Work</th><th>Count</th></tr></thead><tbody>{rows}</tbody></table>
<p>{escape(doc['finish'])}</p><section><h2>Stitch map</h2><p>Read outward from R1. Each circle is a new stitch.
Follow the ring counterclockwise from the top marker. Each solid line points back to one parent on the inner ring.
The top labels name the rounds. Other numbers mark stitch positions. × single crochet · + child of an increase · − decrease over two parents.</p>{chart}</section>{proof}</html>
"""
