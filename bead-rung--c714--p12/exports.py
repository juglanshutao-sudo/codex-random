"""Two workshop documents, both drawn from the decoded order."""
from math import ceil, gcd
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from pattern import inventory, pack, start_cell


INK = "#1C3940"
MUTED = "#4C6869"
ACCENT = "#B15136"
LINE = "#BDCECA"
CREAM = "#FAF8F2"


def contrast(fill):
    rgb = [int(fill[i:i+2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    return "#000000" if sum(a * b for a, b in zip(linear, (.2126, .7152, .0722))) > .179 else "#FFFFFF"


def preview(path, meta, rows):
    around = meta["around"]
    pitch = 27
    width = max(500, (around + 0.5) * pitch + 118)
    chart_x = (width - (around + 0.5) * pitch) / 2 + 6
    top = 155
    height = top + len(rows) * 24 + 66
    title = escape(meta["title"])
    heading_size = min(33, (width - 70) / max(1, len(meta["title"]) * .75))
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height}" viewBox="0 0 {width:g} {height}" role="img">',
           f'<title>{title} · unrolled bead chart</title>',
           '<desc>Outside view reconstructed from needle order. Round one is at the bottom. A dot marks the first worked bead of each round.</desc>',
           f'<rect width="100%" height="100%" fill="{CREAM}"/>',
           '<g font-family="sans-serif">',
           f'<text x="30" y="33" fill="{ACCENT}" font-size="11" letter-spacing="2">BEAD RUNG  /  UNROLLED CHART</text>',
           f'<text x="30" y="77" fill="{INK}" font-family="serif" font-size="{heading_size:g}">{title}</text>',
           f'<text x="30" y="103" fill="{MUTED}" font-size="13">{around} around   ·   {len(rows)} rounds   ·   work {meta["travel"]}   ·   start in column {meta["start_column"]}</text>']
    for c in range(around):
        x = chart_x + (c + .5) * pitch
        svg.append(f'<text text-anchor="middle" x="{x:g}" y="143" fill="{MUTED}" font-size="10">{c+1}</text>')
    for r in reversed(range(len(rows))):
        y = top + (len(rows) - r - 1) * 24
        svg.append(f'<text text-anchor="end" x="{chart_x - 13:g}" y="{y+15}" fill="{MUTED}" font-size="11">{r+1}</text>')
        for c, code in enumerate(rows[r]):
            x = chart_x + (c + (r % 2) * .5) * pitch
            fill = meta["palette"][code]["hex"]
            foreground = contrast(fill)
            svg.append(f'<rect x="{x:g}" y="{y}" width="25.5" height="21" rx="7" fill="{fill}" stroke="{INK}" stroke-width=".6"/>')
            svg.append(f'<text x="{x+12.75:g}" y="{y+15}" text-anchor="middle" fill="{foreground}" font-size="12">{code}</text>')
            if c == start_cell(meta, r):
                svg.append(f'<circle cx="{x+4.8:g}" cy="{y+5.3}" r="2" fill="{foreground}"/>')
    svg += [f'<path d="M30 {height-49} H{width-30:g}" stroke="{LINE}"/>',
            f'<text x="30" y="{height-27}" fill="{INK}" font-size="12">Read round 1 from the base. The dot marks each round\'s first worked bead.</text>',
            '</g></svg>']
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")


def sheet(path, order, meta, rows, needle):
    page_w, page_h = A4
    left, right = 40, page_w - 40
    doc = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    doc.setTitle(meta["title"] + " | Needle order")
    doc.setAuthor("Bead Rung")
    counts = inventory(needle)
    page = 0

    def text(x, y, value, size=10, font="Helvetica", color=INK, max_w=None):
        if max_w:
            length = doc.stringWidth(value, font, size)
            if length > max_w:
                size *= max_w / length
        doc.setFillColor(colors.HexColor(color))
        doc.setFont(font, size)
        doc.drawString(x, y, value)

    def rule(y):
        doc.setStrokeColor(colors.HexColor(LINE))
        doc.setLineWidth(.6)
        doc.line(left, y, right, y)

    def header():
        nonlocal page
        page += 1
        text(left, page_h - 45, "BEAD RUNG   /   STRINGING SHEET", 9, "Helvetica-Bold", ACCENT)
        text(right-54, page_h-45, f"PAGE   {page:02}", 9, "Helvetica-Bold", MUTED)
        text(left, page_h - 85, meta["title"], 29, "Times-Bold", max_w=right-left)
        text(left, page_h-106, f"{meta['around']} around   /   {order['motif_rounds']} motif rounds x {meta['copies']} copies   /   {len(needle)} beads total", 10)
        rule(page_h-120)
        text(left, page_h-140, "Load top to bottom. Inside each line follow chips from left to right.", 11, "Helvetica-Bold")
        text(left, page_h-156, "A chip gives its color letter and quantity. Tick a box after finishing the numbered range.", 9, color=MUTED)
        return page_h - 184

    def footer():
        rule(43)
        text(left, 27, "Work from the free end. The last bead loaded is the first one crocheted.", 8, color=MUTED)
        doc.showPage()

    y = header()
    text(left, y, "PULL THESE BEADS", 9, "Helvetica-Bold", ACCENT)
    y -= 22
    for idx, (code, info) in enumerate(meta["palette"].items()):
        x = left + (idx % 2) * ((right-left)/2)
        yy = y - (idx//2)*19
        doc.setFillColor(colors.HexColor(info["hex"]))
        doc.setStrokeColor(colors.HexColor(MUTED))
        doc.circle(x+6, yy+3, 6, fill=1)
        text(x+18, yy, f"{code}   {info['name']}", 10, max_w=166)
        text(x+188, yy, f"x {counts[code]}", 10, "Helvetica-Bold")
    y -= ceil(len(meta["palette"]) / 2) * 19 + 3
    cycle = (2 * meta["around"]) // gcd(order["motif_rounds"], 2 * meta["around"])
    text(left, y, f"Registered seam returns after {cycle} motif {'copy' if cycle == 1 else 'copies'}.", 9, color=MUTED)
    y -= 24
    around = meta["around"]
    for i in range(len(rows)):
        group = pack(needle[i*around:(i+1)*around])
        row_height = max(35, ceil(len(group)/8)*22 + 12)
        if y - row_height < 49:
            footer()
            y = header()
        rule(y+5)
        doc.setStrokeColor(colors.HexColor(MUTED))
        doc.rect(left, y-16, 9, 9)
        text(left+17, y-13, f"{i*around+1} - {(i+1)*around}", 10, "Helvetica-Bold")
        text(left+17, y-26, f"work round {len(rows)-i}", 8, color=MUTED)
        for j, (code, count) in enumerate(group):
            x = left+103+(j%8)*51
            yy = y-12 - 22*(j//8)
            fill = meta["palette"][code]["hex"]
            doc.setFillColor(colors.HexColor(fill))
            doc.setStrokeColor(colors.HexColor(MUTED))
            doc.roundRect(x, yy-5, 18, 16, 5, fill=1)
            text(x+5.3, yy-.5, code, 9, "Helvetica-Bold", contrast(fill))
            text(x+20, yy-.5, f"x{count}", 9)
        y -= row_height
    footer()
    doc.save()
