"""A4 pattern sheet. Sheet coordinates and output SVG user units are paper mm."""
from math import ceil, dist
from xml.etree import ElementTree as ET
from geometry import ModelError

INK = '#193642'
ACCENT = '#a54b2a'
FIELD = (14, 57, 182, 175)


def add(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace('_','-'):str(v) for k,v in attrs.items()})


def label(svg,x,y,words,size=3.4,color=INK,**attrs):
    add(svg,'text',x=x,y=y,fill=color,font_family='DejaVu Sans, sans-serif',
        font_size=size,**attrs).text = words


def line(svg,p,q,**attrs):
    return add(svg,'line',x1=p[0],y1=p[1],x2=q[0],y2=q[1],**attrs)


def extent(points):
    x,y = zip(*points)
    return min(x),min(y),max(x)-min(x),max(y)-min(y)


def sheet(model,panel):
    name = panel['id']
    ox,oy,w,h = FIELD
    pts = panel['flat_mm']
    rotations = [pts,[(-y,x) for x,y in pts]]
    def load(option):
        _,_,sw,sh = extent(option)
        return max(sw/w,sh/h)
    coords = min(rotations,key=load)
    left,top,width,height = extent(coords)
    if load(coords) > 1:
        needed = ceil(model['scale']*load(coords))
        raise ModelError(f'Face {name} exceeds the A4 cutting field. Set scale to {needed} or greater.')
    if min(width,height)<1 or model['true_mm']/model['scale']<5:
        raise ModelError(f'Face {name} is too small for the printed registration marks. Reduce scale denominator or enlarge footprint.')
    points = [(round(ox+(w-width)/2+x-left,6),round(oy+(h-height)/2+y-top,6)) for x,y in coords]
    p,q = [points[i] for i in panel['seam_indices']]
    p_length = dist(p,q)
    svg = ET.Element('svg',dict(xmlns='http://www.w3.org/2000/svg',width='210mm',height='297mm',viewBox='0 0 210 297'))
    add(svg,'title').text = f'Hip Trace / Face {name} / 1:{model["scale"]:g}'
    add(svg,'desc').text = 'Cut the solid outline. Match the short and long edge marks, then tape underneath.'
    add(svg,'rect',width=210,height=297,fill='white')
    label(svg,14,17,'HIP TRACE   /   PATTERN ROOM',3.4,ACCENT,letter_spacing='.6')
    label(svg,14,33,f'Roof face {name}',10)
    label(svg,195,31,f'1 : {model["scale"]:g}',6,text_anchor='end')
    line(svg,(14,39),(196,39),stroke=INK,stroke_width=.4)
    label(svg,14,47,f'Pitch   {panel["pitch_deg"]:.2f}°')
    label(svg,196,47,f'Paper seam   {p_length:.2f} mm',text_anchor='end')
    add(svg,'polygon',id=f'cut-{name}',points=' '.join(f'{x},{y}' for x,y in points),
        fill='#f5f6f3',stroke=INK,stroke_width=.24,stroke_linejoin='round')
    line(svg,p,q,id=f'seam-{name}',stroke=ACCENT,stroke_width=.32)
    center = tuple(sum(vals)/len(points) for vals in zip(*points))
    for index, (fraction, tick_length) in enumerate(((.27,2.4),(.66,4.8)),1):
        loc = tuple(a+(b-a)*fraction for a,b in zip(p,q))
        d = dist(loc,center)
        tick_end = tuple(a+(b-a)*min(.55,tick_length/d) for a,b in zip(loc,center))
        line(svg,loc,tick_end,id=f'mark-{index}',stroke=INK,stroke_width=.45)
    line(svg,(14,242),(196,242),stroke=INK,stroke_width=.3)
    label(svg,14,251,'ASSEMBLY',3.3,ACCENT,letter_spacing='.45')
    label(svg,14,258,'Cut around each outline. Match short to short and long to long.')
    fold = 'mountain' if model['envelope']=='lower' else 'valley'
    label(svg,14,265,f'Tape the backs. Bend {model["bend_from_flat_deg"]:.2f}° from flat ({fold}, print side up).')
    label(svg,14,276,f'Space length   {model["true_mm"]:.2f} mm   /   Plan length   {model["plan_mm"]:.2f} mm',3.2)
    for x in (14,64):
        line(svg,(x,283),(x,287),stroke=INK,stroke_width=.3)
    line(svg,(14,285),(64,285),id='check-50',stroke=INK,stroke_width=.4)
    label(svg,69,286,'50 mm at 100% print size',3)
    label(svg,196,286,f'{name}   /   A4',3,text_anchor='end')
    ET.indent(svg)
    return ET.tostring(svg,encoding='utf-8',xml_declaration=True)
