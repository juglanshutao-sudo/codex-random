"""Compose reproducible SVG intaglio plates. Python standard library."""
import argparse
import json
import cmath
from dataclasses import dataclass
from math import pi, sin
from pathlib import Path
from xml.etree import ElementTree as ET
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
    depth: int
    motif: str


EDITIONS = {
    'vespers': Edition('Vespers', 'I', 8, 3, ('#224755','#438c91','#bf5748','#ec9867','#f5ce7e','#f1dcab'), 16, 'flame'),
    'lauds': Edition('Lauds', 'II', 7, 4, ('#344e41','#78996c','#c58b30','#e4ae63','#f5d77d','#f4e3b3'), 12, 'reed'),
    'compline': Edition('Compline', 'III', 9, 3, ('#273556','#5e75a4','#8a526e','#c18587','#d6c2a5','#ece0bc'), 15, 'lens')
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
    }[motif]
    return [bezier(*curve, t/8) for curve in curves for t in range(8)]


def svg_path(d, fill, stroke='none', width=0):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width:.3f}" stroke-linejoin="round"/>'


def lens_glass(base, put, col, lead, parity, depth):
    """Transverse arcs bridge both wedge mirrors into a lunar corona."""
    angle = cmath.phase(base[2])
    foot = abs(base[1])

    def polar(t, radius):
        return put(foot * radius * cmath.exp(1j * t * angle))

    def ribbon(lower, upper, fill):
        steps = [k/12 for k in range(13)]
        vertices = [polar(t,lower(t)) for t in steps]
        vertices.extend(polar(t,upper(t)) for t in reversed(steps))
        return svg_path('M'+'L'.join(map(coord,vertices))+'Z',fill,INK,lead*.68)

    # A chain of pale crescents, with their bellies facing across each mirror.
    wave = lambda t: sin(pi*t/2)**2
    forms = [ribbon(lambda t: .33+.20*wave(t), lambda t: .38+.39*wave(t),
                    col[(4,3,5,2)[depth%4]])]
    forms.append(ribbon(lambda t: .76+.055*wave(t), lambda t: .79+.070*wave(t),
                        col[3 if parity else 1]))
    diamond = [polar(.52,.17),polar(.73,.25),polar(.52,.32),polar(.31,.25)]
    forms.append(svg_path('M'+'L'.join(map(coord,diamond))+'Z',col[5],INK,lead*.35))
    return ''.join(forms)


def ornament(tile, base, edition, motif, reverse=False):
    z = tile.vertices
    center = sum(z) / 3
    size = (1-abs(center)**2)
    lead = max(.16, 1.45*size)
    col = edition.pigments
    parity = (tile.depth + reverse) % 2
    colors = (0, 0, 1, 0, 2, 0, 1, 2)
    field = col[colors[tile.depth % len(colors)]]
    d = 'M' + coord(z[0]) + ''.join(arc(z[k], z[(k+1)%3]) for k in range(3)) + 'Z'
    # A narrow reflection of light on the lead keeps the dark panes legible.
    shapes = [svg_path(d, field, INK, lead*1.45)]
    if motif == 'lens' and size > .11:
        shapes.append(svg_path(d,'none','#8c8586',lead*.35))
    put = placement(tile)
    if size < .045:
        return ''.join(shapes)
    if motif == 'lens':
        shapes.append(lens_glass(base,put,col,lead,parity,tile.depth))
        return ''.join(shapes)
    points = leaf(base[1],base[2],motif)
    shape = 'M'+'L'.join(coord(put(v)) for v in points)+'Z'
    accent = col[(4,3,2,4,1,3)[tile.depth%6]]
    shapes.append(svg_path(shape, accent, INK, lead*.56))
    # A slim clear sliver on the second facet and a cold interior vein.
    strip = [.23*base[1], .84*base[1], .57*base[1]+.19*base[2]]
    shapes.append(svg_path('M'+'L'.join(coord(put(v)) for v in strip)+'Z', col[5 if parity else 1], INK, lead*.45))
    if size > .33:
        # Pair samples from the two sides so the vein follows the drawn cut.
        vein = [(points[k]+points[-k])/2 for k in (2,3,4,5)]
        shapes.append(svg_path('M'+'L'.join(coord(put(v)) for v in vein),'none',INK,lead*.55))
    return ''.join(shapes)


def label(x,y,txt,size=11,anchor='start',spacing=1.3,serif=False):
    font = 'Georgia,serif' if serif else 'Arial,sans-serif'
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{font}" font-size="{size}" letter-spacing="{spacing}" fill="{INK}">{txt}</text>'


def check_recipe(recipe):
    fields = {'format','edition','order','valence','depth','motif'}
    if not isinstance(recipe,dict) or set(recipe) != fields:
        raise ValueError('incomplete or unrecognized recipe')
    if recipe['format'] != 'disk-vespers/1' or recipe['edition'] not in EDITIONS:
        raise ValueError('unrecognized edition or recipe format')
    for name,allowed in [('order',range(7,11)),('valence',(3,4)),('depth',range(19))]:
        if type(recipe[name]) is not int or recipe[name] not in allowed:
            raise ValueError(f'invalid {name} in recipe')
    if recipe['motif'] not in ('flame','reed','lens'):
        raise ValueError('invalid motif in recipe')
    return recipe


def read_recipe(path):
    root = ET.parse(path).getroot()
    node = root.find('{http://www.w3.org/2000/svg}metadata[@id="recipe"]')
    if node is None or not node.text:
        raise ValueError('missing Disk Vespers recipe metadata')
    return check_recipe(json.loads(node.text))


def plate(name, p=None, q=None, depth=None, motif=None):
    edition = EDITIONS[name]
    p = edition.p if p is None else p
    q = edition.q if q is None else q
    depth = edition.depth if depth is None else depth
    motif = edition.motif if motif is None else motif
    recipe = check_recipe(dict(format='disk-vespers/1',edition=name,order=p,
                               valence=q,depth=depth,motif=motif))
    base = chamber(p,q)
    tiles = list(sector_ball(p,q,depth))
    sectors = []
    for sector_id,mirrored in [('sector',False),('reverse',True)]:
        pane = ''.join(ornament(t,base,edition,motif,mirrored) for t in tiles)
        sectors.append(f'<g id="{sector_id}">{pane}</g>')
    s = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 760 930" width="760" height="930" role="img" aria-labelledby="title desc">',
         '<style>@media screen and (max-width:759px){svg:root{width:100vw;height:122.368421vw}}</style>',
         f'<title id="title">{edition.title} · Disk Vespers</title>',
         '<metadata id="recipe">'+json.dumps(recipe,sort_keys=True,separators=(',',':'))+'</metadata>',
         f'<desc id="desc">A {p}-fold stained-glass window with {2*p*len(tiles)} reflected triangle panes. Edition {edition.ordinal}, mirror orders {p}, {q}, 2, depth {depth}, motif {motif}.</desc>',
         '<defs>'+''.join(sectors)+'</defs>',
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
        s.append(f'<g transform="rotate({360*k/p:.7f})"><use xlink:href="#sector"/><use xlink:href="#reverse" transform="scale(1 -1)"/></g>')
    s += [f'<circle r="310.5" fill="none" stroke="{edition.pigments[4]}" stroke-width="1.0"/>','</g>',
          label(46,786,'THE CANONICAL HOURS',11,spacing=1.9),
          label(42,856,edition.title,74,spacing=-2.8,serif=True),
          label(714,786,'WINDOW STUDY   /   '+edition.ordinal,11,'end',1.8),
          label(714,821,f'{p} · {q} · 2',27,'end',2,True),
          label(714,846,f'{2*p*len(tiles):,} panes  /  {depth} layers',14,'end',.2),
          label(46,907,'POINCARÉ DISK',11,spacing=1.5),
          label(714,907,'CUT    /    '+motif.upper(),11,'end',1.2)]
    for i,color in enumerate(edition.pigments[:5]):
        s.append(f'<rect x="{331+i*20}" y="898" width="15" height="8" fill="{color}"/>')
    return '\n'.join(s+['</svg>',''])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    source = ap.add_mutually_exclusive_group()
    source.add_argument('--edition',choices=EDITIONS)
    source.add_argument('--from-plate',type=Path,help='read the embedded recipe from an exported SVG')
    ap.add_argument('--order',type=int,choices=range(7,11),help='central mirror order')
    ap.add_argument('--valence',type=int,choices=(3,4),help='second mirror order')
    ap.add_argument('--depth',type=int,choices=range(0,19),metavar='0..18')
    ap.add_argument('--motif',choices=('flame','reed','lens'))
    ap.add_argument('-o','--output',type=Path,help='output path (default: edition-name.svg)')
    args = ap.parse_args()
    try:
        recipe = read_recipe(args.from_plate) if args.from_plate else {}
        name = recipe.get('edition',args.edition or 'vespers')
        options = []
        for key in ('order','valence','depth','motif'):
            value = getattr(args,key)
            options.append(recipe.get(key) if value is None else value)
        output = args.output or Path(name+'.svg')
        if args.from_plate and output.resolve() == args.from_plate.resolve():
            ap.error('choose a different output path from the source plate')
        output.write_bytes(plate(name,*options).encode('utf-8'))
    except (OSError,ValueError,TypeError,ET.ParseError) as error:
        ap.error(str(error))
    print(output)


if __name__ == '__main__':
    main()
