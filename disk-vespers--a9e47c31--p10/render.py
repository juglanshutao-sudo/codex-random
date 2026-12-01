"""Compose reproducible SVG intaglio plates. Python standard library."""
import argparse
import cmath
from dataclasses import dataclass
from math import pi, sin, cos
from pathlib import Path
from geometry import chamber, placement, sector_ball

RADIUS = 310
PAPER = '#f5efe2'
INK = '#242523'


@dataclass(frozen=True)
class Edition:
    title: str
    ordinal: str
    p: int
    q: int
    pigments: tuple
    names: tuple
    motif: str


EDITIONS = {
    'vespers': Edition('Vespers', 'I', 8, 3, ('#224755','#438c91','#bf5748','#ec9867','#f5ce7e','#f1dcab'), ('PETROL','VERDIGRIS','MADDER','AMBER'), 'flame'),
    'lauds': Edition('Lauds', 'II', 7, 4, ('#344e41','#78996c','#c58b30','#e4ae63','#f5d77d','#f4e3b3'), ('CYPRESS','SAGE','OCHRE','HONEY'), 'reed'),
    'compline': Edition('Compline', 'III', 9, 3, ('#273556','#5e75a4','#8a526e','#c18587','#d6c2a5','#ece0bc'), ('INDIGO','SMALT','MAUVE','ROSE'), 'lens')
}


def coord(point):
    return f'{point.real * RADIUS:.3f} {point.imag * RADIUS:.3f}'


def arc(a, b):
    """Small arc of the unique orthogonal circle; lines through zero."""
    cross = (a.conjugate()*b).imag
    if abs(cross) < 1e-10 * max(1e-12, abs(a) * abs(b)):
        return 'L' + coord(b)
    aa = (1 + abs(a)**2) / 2
    bb = (1 + abs(b)**2) / 2
    center = complex(aa*b.imag - bb*a.imag, a.real*bb - b.real*aa) / cross
    radius = abs(a-center) * RADIUS
    sweep = int(((a-center).conjugate()*(b-center)).imag > 0)
    return f'A{radius:.3f} {radius:.3f} 0 0 {sweep} ' + coord(b)


def bezier(a, b, c, d, t):
    v = 1-t
    return v**3*a + 3*v*v*t*b + 3*v*t*t*c + t**3*d


def leaf(foot, tip, motif):
    """Hand-cut leaf inside the parent triangle. Coordinates use its two arms."""
    def at(a, b):
        return a*foot + b*tip

    root, end = at(.085,.035), at(.16,.70)
    curves = {
        'flame': [(root, at(.46,.02), at(.55,.40), end), (end, at(.14,.54), at(.02,.25), root)],
        'reed': [(root, at(.25,.02), at(.51,.22), end), (end, at(.30,.41), at(.05,.30), root)],
        'lens': [(root, at(.53,.03), at(.38,.44), end), (end, at(.07,.42), at(.03,.25), root)],
    }[motif]
    return [bezier(*curve, t/8) for curve in curves for t in range(8)]


def svg_path(d, fill, stroke='none', width=0):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width:.3f}" stroke-linejoin="round"/>'


def ornament(tile, base, edition, motif):
    z = tile.vertices
    center = sum(z) / 3
    size = (1-abs(center)**2)
    lead = max(.16, 1.45*size)
    col = edition.pigments
    parity = tile.depth % 2
    colors = (0, 0, 1, 0, 2, 0, 1, 2)
    field = col[colors[tile.depth % len(colors)]]
    d = 'M' + coord(z[0]) + ''.join(arc(z[k], z[(k+1)%3]) for k in range(3)) + 'Z'
    shapes = [svg_path(d, field, INK, lead)]
    put = placement(tile)
    if size < .04:
        return ''.join(shapes)
    points = leaf(base[1],base[2],motif)
    shape = 'M'+'L'.join(coord(put(v)) for v in points)+'Z'
    accent = col[(4,3,2,4,1,3)[tile.depth%6]]
    shapes.append(svg_path(shape, accent, INK, lead*.56))
    # A slim clear sliver on the second facet and a cold interior vein.
    strip = [.23*base[1], .84*base[1], .57*base[1]+.19*base[2]]
    shapes.append(svg_path('M'+'L'.join(coord(put(v)) for v in strip)+'Z', col[5 if parity else 1], INK, lead*.45))
    if size > .16:
        vein = [.18*base[1]+.08*base[2], .32*base[1]+.21*base[2], .27*base[1]+.43*base[2]]
        shapes.append(svg_path('M'+'L'.join(coord(put(v)) for v in vein),'none',INK,lead*.55))
    return ''.join(shapes)


def label(x,y,txt,size=11,anchor='start',spacing=1.3,serif=False):
    font = 'Georgia,serif' if serif else 'Arial,sans-serif'
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{font}" font-size="{size}" letter-spacing="{spacing}" fill="{INK}">{txt}</text>'


def plate(name, p=None, q=None, depth=16, motif=None):
    edition = EDITIONS[name]
    p,q = p or edition.p, q or edition.q
    motif = motif or edition.motif
    base = chamber(p,q)
    tiles = list(sector_ball(p,q,depth))
    pane = ''.join(ornament(t,base,edition,motif) for t in tiles)
    s = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 760 930" width="760" height="930" role="img" aria-labelledby="title desc">',
         f'<title id="title">{edition.title} · Disk Vespers</title>',
         f'<desc id="desc">A {p}-fold stained-glass window with {2*p*len(tiles)} reflected triangle panes. Edition {edition.ordinal}, mirror orders {p}, {q}, 2, depth {depth}, motif {motif}.</desc>',
         f'<defs><g id="sector">{pane}</g></defs>',
         f'<rect width="760" height="930" fill="{PAPER}"/>',
         '<g stroke="#534d41" stroke-width=".9"><path d="M46 65H714M46 750H714M46 882H714"/></g>',
         label(46,49,'DISK VESPERS',14,spacing=3.3), label(714,49,'FOLIO   /   '+edition.ordinal,12,'end',2.0),
         '<g transform="translate(380 408)">',
         f'<circle r="326" fill="{INK}"/><circle r="322.8" fill="none" stroke="{edition.pigments[4]}" stroke-width="1.2"/>']
    # Milgrain border, with an engraved point at each sector axis.
    for k in range(8*p):
        angle = k*2*pi/(8*p)
        dot = (317.6+0j)*cmath.exp(1j*angle)
        s.append(f'<circle cx="{dot.real:.2f}" cy="{dot.imag:.2f}" r="{1.8 if k%4==0 else .85}" fill="{edition.pigments[4]}"/>')
    for k in range(p):
        s.append(f'<g transform="rotate({360*k/p:.7f})"><use xlink:href="#sector"/><use xlink:href="#sector" transform="scale(1 -1)"/></g>')
    s += [f'<circle r="310.5" fill="none" stroke="{edition.pigments[4]}" stroke-width="1.0"/>','</g>',
          label(46,786,'THE CANONICAL HOURS',11,spacing=1.9),
          label(42,856,edition.title,74,spacing=-2.8,serif=True),
          label(714,786,'WINDOW STUDY   /   '+edition.ordinal,11,'end',1.8),
          label(714,821,f'{p} · {q} · 2',27,'end',2,True),
          label(714,846,f'{2*p*len(tiles):,} panes  /  {depth} reflections',14,'end',.2),
          label(46,907,'POINCARÉ DISK',11,spacing=1.5),
          label(714,907,'CUT    /    '+motif.upper(),11,'end',1.2)]
    for i,color in enumerate(edition.pigments[:5]):
        s.append(f'<rect x="{331+i*20}" y="898" width="15" height="8" fill="{color}"/>')
    return '\n'.join(s+['</svg>',''])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--edition',choices=EDITIONS,default='vespers')
    ap.add_argument('--order',type=int,choices=range(7,11),help='central mirror order')
    ap.add_argument('--valence',type=int,choices=(3,4),help='second mirror order')
    ap.add_argument('--depth',type=int,choices=range(0,19),default=16,metavar='0..18')
    ap.add_argument('--motif',choices=('flame','reed','lens'))
    ap.add_argument('-o','--output',type=Path,default=Path('vespers.svg'))
    args = ap.parse_args()
    args.output.write_text(plate(args.edition,args.order,args.valence,args.depth,args.motif),encoding='utf-8')
    print(args.output)


if __name__ == '__main__':
    main()
