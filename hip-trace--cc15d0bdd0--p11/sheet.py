"""A4 pattern sheet. Sheet coordinates and output SVG user units are paper mm."""
from math import ceil, dist
from xml.etree import ElementTree as ET
from geometry import ModelError, edges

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


def registration(svg, points, p, q, name):
    # Work in seam coordinates to find the paper depth at each printed tick.
    length = dist(p,q)
    along = tuple((b-a)/length for a,b in zip(p,q))
    inward = (-along[1],along[0])
    def project(pt,axis):
        return sum((x-origin)*a for x,origin,a in zip(pt,p,axis))
    if sum(project(pt,inward) for pt in points)<0:
        inward = tuple(-v for v in inward)
    profile = [(project(pt,along),project(pt,inward)) for pt in points]

    def depth(station):
        return max(y + (station-x)*(v-y)/(u-x) for (x,y),(u,v) in edges(profile)
                   if min(x,u)<=station<=max(x,u) and u!=x)

    ticks = [('mark-1',.27*length),('mark-2',.66*length),('mark-2-companion',.66*length+1.1)]
    for key,s in ticks:
        # Allow for the full ink width and leave 0.10 mm before the far cut.
        available = min(depth(s-.20),depth(s+.20))-.10
        if available < .65:
            raise ModelError(f'Face {name} is too narrow at the registration marks. Reduce scale denominator or reshape this corner.')
        origin = tuple(a+s*v for a,v in zip(p,along))
        end = tuple(a+min(2.6,available)*v for a,v in zip(origin,inward))
        line(svg,origin,end,id=key,stroke=INK,stroke_width=.40)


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
    add(svg,'desc').text = 'Cut the solid outline. Match the single and double ticks, then tape underneath.'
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
    registration(svg,points,p,q,name)
    line(svg,(14,242),(196,242),stroke=INK,stroke_width=.3)
    label(svg,14,251,'ASSEMBLY',3.3,ACCENT,letter_spacing='.45')
    label(svg,14,258,'Cut both outlines. Match the single ticks, then match the double ticks.')
    fold = 'mountain' if model['envelope']=='lower' else 'valley'
    label(svg,14,265,f'Tape the backs. Bend {model["bend_from_flat_deg"]:.2f}° from flat ({fold}, print side up).')
    label(svg,14,271,'Use angle-gauge.svg to check the opening perpendicular to the ridge.',3.0)
    label(svg,14,277,f'Space length   {model["true_mm"]:.2f} mm   /   Plan length   {model["plan_mm"]:.2f} mm',3.2)
    for x in (14,64):
        line(svg,(x,283),(x,287),stroke=INK,stroke_width=.3)
    line(svg,(14,285),(64,285),id='check-50',stroke=INK,stroke_width=.4)
    label(svg,69,286,'50 mm at 100% print size',3)
    label(svg,196,286,f'{name}   /   A4',3,text_anchor='end')
    ET.indent(svg)
    return ET.tostring(svg,encoding='utf-8',xml_declaration=True)


def angle_gauge(model):
    """Cross-section template whose contacting arms enclose the small opening."""
    from math import cos, radians, sin
    bend = model['bend_from_flat_deg']
    opening = 180-bend
    half = radians(opening/2)
    reach, drop = 65*sin(half), 65*cos(half)
    tip = (105,77)
    left, right = (105-reach,77+drop), (105+reach,77+drop)
    shape = [tip,left,(left[0],left[1]+24),(right[0],right[1]+24),right]
    svg = ET.Element('svg',dict(xmlns='http://www.w3.org/2000/svg',width='210mm',height='297mm',viewBox='0 0 210 297'))
    add(svg,'title').text = f'Hip Trace / Assembly angle / {opening:.2f} degrees'
    add(svg,'desc').text = 'A card gauge with two equal contact edges in a plane perpendicular to the ridge.'
    add(svg,'rect',width=210,height=297,fill='white')
    label(svg,14,17,'HIP TRACE   /   ASSEMBLY TOOL',3.4,ACCENT,letter_spacing='.6')
    label(svg,14,33,'Angle gauge',10)
    line(svg,(14,39),(196,39),stroke=INK,stroke_width=.4)
    label(svg,14,48,f'Inside opening    {opening:.2f}°',4.3)
    label(svg,196,48,f'Bend from flat    {bend:.2f}°',3.4,text_anchor='end')
    label(svg,105,67,'RIDGE CONTACT',3,ACCENT,text_anchor='middle')
    add(svg,'polygon',id='gauge-cut',points=' '.join(f'{x:.8f},{y:.8f}' for x,y in shape),
        fill='#f5f6f3',stroke=INK,stroke_width=.24,stroke_linejoin='round')
    for i,point in enumerate((left,right),1):
        line(svg,tip,point,id=f'contact-{i}',stroke=ACCENT,stroke_width=.28)
    label(svg,14,184,'CHECK THE FOLD',3.3,ACCENT,letter_spacing='.45')
    line(svg,(14,188),(196,188),stroke=INK,stroke_width=.3)
    face = 'unprinted backs (mountain)' if model['envelope']=='lower' else 'printed faces (valley)'
    steps = ['Cut the outlined gauge from stiff card. Each contact edge is 65 mm.',
             f'Place it between the {face}.',
             'Hold the gauge perpendicular to the ridge with its tip on the join.',
             'Adjust the fold until both coloured edges touch the two planes.']
    for i,step in enumerate(steps,1):
        label(svg,14,194+8*i,f'{i}.   {step}')
    if 2*reach<2:
        label(svg,14,247,'Very narrow opening: the tip is below practical hand-cut width.',3.2,ACCENT)
    elif drop<.25:
        label(svg,14,247,'Near-flat fold: the rise is below practical hand-cut resolution.',3.2,ACCENT)
    line(svg,(14,275),(196,275),stroke=INK,stroke_width=.3)
    line(svg,(14,285),(64,285),id='check-50',stroke=INK,stroke_width=.4)
    for x in (14,64):
        line(svg,(x,283),(x,287),stroke=INK,stroke_width=.3)
    label(svg,69,286,'50 mm at 100% print size',3)
    label(svg,196,286,'GAUGE   /   A4',3,text_anchor='end')
    ET.indent(svg)
    return ET.tostring(svg,encoding='utf-8',xml_declaration=True)
