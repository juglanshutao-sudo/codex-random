"""Screen-print-inspired original motifs, with measurements in millimetres."""
from dataclasses import dataclass, replace
from math import sin
from xml.etree import ElementTree as E


SVG = 'http://www.w3.org/2000/svg'
INKS = 'http://www.inkscape.org/namespaces/inkscape'
E.register_namespace('', SVG)
E.register_namespace('inkscape', INKS)
WIDTH, HEIGHT = 182, 208
LEFT, TOP = 14, 30


@dataclass(frozen=True)
class Design:
    title: str
    number: str
    subject: str
    paper: str
    key: str
    colors: tuple
    chalk: str
    offsets: tuple
    center: complex
    edge: float
    register: complex


EDITIONS = {
    'samara': Design('Samara', 'I', 'SEED WINGS', '#f5eeda', '#273c31',
                     ('#49664c','#70835a','#abaf79','#d8c99d','#bd5634'), '#f5e6b8',
                     (.13,.21,-.17,.08,-.25), .8-.4j, 24., .22-.16j),
    'soundings': Design('Soundings', 'II', 'DEPTH CONTOURS', '#efeada', '#1b3943',
                        ('#184a53','#437b78','#75a39b','#b9c9ae','#ce794b'), '#dce7d3',
                        (-.33,.06,.19,.31,-.23), -1.2+2.2j, 22., -.32+.15j),
    'cleavage': Design('Cleavage', 'III', 'CRYSTAL FACES', '#f3e8d5', '#452e32',
                       ('#4d3545','#845263','#ab766f','#ddac88','#d8913e'), '#f5ddba',
                       (.02,-.22,.33,.18,-.31), .6+1.8j, 28., .18+.2j),
}


def node(parent, tag, **attrs):
    return E.SubElement(parent,f'{{{SVG}}}{tag}',{k.replace('_','-'):str(v) for k,v in attrs.items()})


def layer(parent, ident, label):
    group = node(parent,'g',id=ident)
    group.set(f'{{{INKS}}}groupmode','layer')
    group.set(f'{{{INKS}}}label',label)
    return group


def txt(parent,x,y,value,size,**attrs):
    node(parent,'text',x=x,y=y,font_size=size,**attrs).text = str(value)


def coord(p):
    return f'{p.real:.4f},{p.imag:.4f}'


def color_index(name, t, center, edge):
    a,b,c,d = t.corners
    world = ((a+c)/2-complex(WIDTH,HEIGHT)/2)/edge+center
    rank = sum(t.base)
    if name == 'samara':
        band = (world.real+.65*world.imag+1.7*sin(world.imag*.66))%6.8
        if 1.0 < band < 2.6 and t.thick:
            return 4
        return (rank + t.i + (band>3.8)) % 4
    if name == 'soundings':
        stream = (world.imag+2.0*sin(world.real*.70))%6.8
        if stream<.85 and not t.thick:
            return 4
        return min(3,int(stream/1.7))
    if t.i == 0 and t.thick and rank%3==1:
        return 4
    return (t.i + (not t.thick) + int(world.real+.55*world.imag>1)) % 4


def motif(group, name, t, tone, design):
    """Construct each glyph inside the two diagonals, using scale-free coordinates."""
    a,b,c,d = t.corners
    if abs(c-a) < abs(d-b):
        a,b,c,d = b,c,d,a
    if (t.i+t.n)%2:
        a,b,c,d = c,d,a,b
    mid = (a+c)/2
    major,minor = (c-a)/2,(d-b)/2
    def pt(x,y):
        return coord(mid+x*major+y*minor)
    def path(d, ink='none', stroke='none', weight=.3):
        node(group,'path',d=d,fill=ink,stroke=stroke,stroke_width=weight,
             stroke_linecap='round',stroke_linejoin='round')
    light,dark = design.chalk,design.key
    mark = light if tone in (0,1) else dark
    if name=='samara':
        # Teardrop seed coat with a single curling rib; narrow tiles carry awns.
        if t.thick:
            path(f'M{pt(-.79,0)} Q{pt(-.18,-.98)} {pt(.81,0)} Q{pt(-.32,.78)} {pt(-.79,0)}Z',mark)
            reverse = design.colors[tone]
            path(f'M{pt(-.62,.04)} Q{pt(-.15,-.2)} {pt(.62,-.04)}',stroke=reverse,weight=.43)
            p=mid-.43*major+.08*minor
            node(group,'circle',cx=f'{p.real:.4f}',cy=f'{p.imag:.4f}',r='.73',fill=reverse)
        else:
            path(f'M{pt(-.78,0)} Q{pt(-.09,-.52)} {pt(.70,0)} Q{pt(.05,.70)} {pt(-.78,0)}Z',stroke=mark,weight=.33)
            path(f'M{pt(-.51,0)} L{pt(.75,0)}',stroke=mark)
    elif name=='soundings':
        # Nested contours spring from the sides of the tile, sharing a tide direction.
        count = 5 if t.thick else 3
        for j in range(count):
            level = .23 + .69*j/(count-1)
            path(f'M{pt(-level,1-level)} Q{pt(0,-level*1.13)} {pt(level,1-level)}',
                 stroke=mark,weight=.34 if j%2 else .54)
    else:
        # Three nested clefts split one half of a crystal into stepped faces.
        path(f'M{pt(-.88,0)} L{pt(.03,-.84)} L{pt(.77,0)} L{pt(-.1,-.05)}Z',mark)
        count = 3 if t.thick else 2
        for j in range(1,count+1):
            s=j/(count+1)
            path(f'M{pt(-.88*(1-s),s*.14)} L{pt(.02,s*.83)} L{pt(.83*(1-s),s*.14)}',
                 stroke=mark,weight=.32)


def detail_halo(edge, register):
    # The diagonal coordinates span the diamond |x|+|y| <= 1. All motif
    # control points have norm <= 1.16; round caps/seed dots add <= .73 mm.
    return .16*edge + .74 + max(abs(register.real),abs(register.imag))


def render(name, tiles, edge, center, register, palette, detail_tiles=None):
    inks = EDITIONS[palette]
    design = replace(EDITIONS[name],paper=inks.paper,key=inks.key,colors=inks.colors,chalk=inks.chalk)
    root = E.Element(f'{{{SVG}}}svg',{'width':'210mm','height':'297mm','viewBox':'0 0 210 297',
        'role':'img','aria-labelledby':'title desc','font-family':'DejaVu Sans, sans-serif'})
    node(root,'title',id='title').text=f'{design.title} · Fivefold Press'
    node(root,'desc',id='desc').text=f'{design.subject.title()} in an original five-family rhomb print. See tiles.csv for exact clipped areas.'
    defs = node(root,'defs')
    clip = node(defs,'clipPath',id='window',clipPathUnits='userSpaceOnUse')
    node(clip,'rect',width=WIDTH,height=HEIGHT)
    paper = layer(root,'paper','Paper')
    node(paper,'rect',width=210,height=297,fill=design.paper)
    def impression(ident,label):
        outer = layer(root,ident,label)
        page = node(outer,'g',transform=f'translate({LEFT} {TOP})')
        return node(page,'g',clip_path='url(#window)')
    blocks=impression('blocks','Block · rhomb grounds')
    marks=impression('marks','Detail · illustrated pass')
    shifted=node(marks,'g',transform=f'translate({register.real:.4f} {register.imag:.4f})')
    for t in tiles:
        tone=color_index(name,t,center,edge)
        color=design.colors[tone]
        node(blocks,'polygon',id=t.key,points=' '.join(map(coord,t.corners)),fill=color,stroke=color,stroke_width='.07')
    for t in tiles if detail_tiles is None else detail_tiles:
        tone=color_index(name,t,center,edge)
        tile_ink=node(shifted,'g',id=f'mark-{t.key}')
        motif(tile_ink,name,t,tone,design)
    key=layer(root,'furniture','Key · type and scale')
    key.set('fill',design.key)
    def rule(x,y,end):
        node(key,'line',x1=x,x2=end,y1=y,y2=y,stroke=design.key,stroke_width='.26')
    rule(14,12,196)
    txt(key,14,19,'F I V E F O L D   P R E S S',3.1,font_weight='bold')
    txt(key,196,19,f'RHOMB STUDIES     /     {design.number}',2.85,text_anchor='end',letter_spacing='.32')
    txt(key,14,248,f'PLATE  {design.number}     /     {design.subject}',2.8,letter_spacing='.45',font_weight='bold')
    txt(key,14,267,design.title,15.5,font_family='DejaVu Serif, serif')
    # A physical rule can also be checked with a ruler after printing.
    x=176
    rule(x,260,x+20)
    for a in (x,x+10,x+20):
        node(key,'path',d=f'M{a} 258.5v3',stroke=design.key,stroke_width='.26')
    txt(key,196,266,'20 mm',2.8,text_anchor='end')
    rule(14,274,196)
    counts=sum(t.thick for t in tiles)
    txt(key,14,281,f'{counts} thick  /  {len(tiles)-counts} thin',3.05)
    txt(key,196,281,f'Edge {edge:g} mm    ·    Register {register.real:+.2f}, {register.imag:+.2f} mm',2.9,text_anchor='end')
    return E.tostring(root, encoding='utf-8', xml_declaration=True)
