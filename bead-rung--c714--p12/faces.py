"""Orthographic comparisons of three meridians on the decoded bead lattice."""
from math import pi, sin, tau
from xml.sax.saxutils import escape
from exports import ACCENT, CREAM, INK, MUTED, contrast


def faces(path, meta, rows):
    around = meta["around"]
    radius = max(20, 23 * around / tau)
    panel = max(112, 2 * radius + 26)
    width = max(490, 60 + 3 * panel)
    height = 182 + 19 * len(rows)
    x0 = (width-3*panel) / 2
    title = escape(meta["title"])
    heading_size = min(31, (width-60)/(max(1, len(meta["title"]))*.75))
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height}" viewBox="0 0 {width:g} {height}" role="img">',
           f'<title>{title} · three rope views</title>',
           '<desc>Three projections of the same reconstructed outside chart at successive 120-degree rotations. Each column shows the front half of the cylinder. Round one is at the base.</desc>',
           f'<rect width="100%" height="100%" fill="{CREAM}"/>',
           '<g font-family="sans-serif">',
           f'<text x="27" y="29" fill="{ACCENT}" font-size="11" letter-spacing="1.5">BEAD RUNG  /  ROPE STUDY</text>',
           f'<text x="27" y="65" fill="{INK}" font-family="serif" font-size="{heading_size:g}">{title}</text>',
           f'<text x="27" y="87" font-size="12" fill="{MUTED}">{around} around   ·   {len(rows)} rounds   ·   outside view reconstructed from needle order</text>']
    top = 127
    for side in range(3):
        center = x0 + (side+.5) * panel
        angle = tau*side/3
        svg.append(f'<text x="{center:g}" y="115" text-anchor="middle" font-size="12" fill="{INK}">{120*side}°</text>')
        for r, row in enumerate(rows):
            y = top + 19 * (len(rows)-1-r)
            for c, symbol in enumerate(row):
                theta = (tau*(c+(r%2)*.5)/around - angle + pi) % tau - pi
                lo = max(-pi/2, theta-pi/around)
                hi = min(pi/2, theta+pi/around)
                if hi <= lo:
                    continue
                x = center + radius*sin(lo)
                w = radius*(sin(hi)-sin(lo))
                if w < .5:
                    continue
                inset = min(.55, w*.08)
                fill = meta["palette"][symbol]["hex"]
                svg.append(f'<rect x="{x+inset:.2f}" y="{y}" width="{w-2*inset:.2f}" height="18" rx="{min(5,w/3):.2f}" fill="{fill}" stroke="{INK}" stroke-width=".4"/>')
                if w >= 13:
                    svg.append(f'<text x="{x+w/2:.2f}" y="{y+13}" text-anchor="middle" font-size="10" fill="{contrast(fill)}">{symbol}</text>')
    svg += [f'<line x1="27" x2="{width-27:g}" y1="{height-39}" y2="{height-39}" stroke="#bdceca"/>',
            f'<text x="27" y="{height-18}" font-size="11" fill="{MUTED}">Three rotations of one strand. Round 1 is at the base of each view.</text>',
            '</g></svg>']
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")
