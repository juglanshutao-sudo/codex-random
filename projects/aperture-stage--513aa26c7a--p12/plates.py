"""Plotters use the viewBox units directly as millimetres on every cut sheet."""
from html import escape
from itertools import groupby
from scene import size, depths
from folding import span_checks, description

CUT='#a52c27'
FOLD='#155d8a'
BLACK='#28383b'


def f(v):
    return f'{v:.7f}'.rstrip('0').rstrip('.') or '0'


def rect(x,y,w,h,fill,stroke='none',weight=.25):
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>'


def line(x,y,u,v,color,width=.25,dash=''):
    return f'<path d="M{f(x)} {f(y)} L{f(u)} {f(v)}" stroke="{color}" fill="none" stroke-width="{width}" stroke-dasharray="{dash or "none"}"/>'


def label(x,y,value,height=3,color=BLACK):
    return f'<text x="{f(x)}" y="{f(y)}" font-family="DejaVu Sans, Noto Sans CJK SC, sans-serif" font-size="{height}" fill="{color}">{escape(str(value))}</text>'


def page(w,h,items,title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(w)}mm" height="{f(h)}mm" viewBox="0 0 {f(w)} {f(h)}">'
            f'<title>{escape(title)}</title>'+''.join(items)+'</svg>\n')


def header(title,subtitle):
    return [label(12,13,title,5),label(12,21,subtitle)]


def closed_runs(flags):
    for active, group in groupby(enumerate(flags),key=lambda p:p[1]):
        indices=[p[0] for p in group]
        if active:
            yield indices[0],indices[-1]+1


def plate(s,i):
    layer=s['layers'][i]
    rows=layer['rows']
    w,h=size(s)
    c=s['cell_mm']
    pw,ph=max(210,w+24),max(148,h+53)
    x0,y0=12,31
    items=header(f'{i+1:02d}   {layer["name"]}',f'FACE UP   /   {f(w)} x {f(h)} mm   /   solid red = cut   /   pale grey = retained paper')
    for y,row in enumerate(rows):
        for a,b in closed_runs([v=='#' for v in row]):
            items.append(rect(x0+a*c,y0+y*c,(b-a)*c,c,'#e9edeb'))
    items.append(f'<g id="cut" data-layer="{i+1}">')
    # Each material/void boundary occurs once, including the outside boundary.
    n,m=len(rows[0]),len(rows)
    def keep(x,y):
        return 0<=x<n and 0<=y<m and rows[y][x]=='#'
    for y in range(m+1):
        for a,b in closed_runs([keep(x,y-1)!=keep(x,y) for x in range(n)]):
            items.append(line(x0+a*c,y0+y*c,x0+b*c,y0+y*c,CUT))
    for x in range(n+1):
        for a,b in closed_runs([keep(x-1,y)!=keep(x,y) for y in range(m)]):
            items.append(line(x0+x*c,y0+a*c,x0+x*c,y0+b*c,CUT))
    items+=['</g>',line(x0,y0+h+8,x0+20,y0+h+8,BLACK,.5),label(x0+23,y0+h+9,'20 mm  /  print at actual size')]
    return page(pw,ph,items,layer['name'])


def strip_plan(s):
    """Profile: end tab, gap, doubled inner tab, gap, ... end tab."""
    tab=min(5,s['cell_mm'])
    folds=[]
    pads=[]
    cursor=0
    for i,layer in enumerate(s['layers']):
        if i:
            gap=layer['gap_before_mm']
            folds.append((cursor+gap/2,'HINGE'))
            cursor+=gap
            folds.append((cursor,'ROOT'))
        pads.append((cursor,tab,i+1))
        cursor+=tab
        if 0<i<len(s['layers'])-1:
            folds.append((cursor,'RETURN'))
            cursor+=tab
        if i<len(s['layers'])-1:
            folds.append((cursor,'ROOT'))
    return cursor,folds,pads


def strip(s,side):
    w,h=size(s)
    length,folds,pads=strip_plan(s)
    x0,y0=12,32
    issues=[span for span in span_checks(s) if span['status']!='clear']
    items=header(f'BELLOWS   /   {side}', 'Red outline: cut. Blue dash: root. Dot: inward hinge. Dash-dot: double tab back.')
    items.append(rect(x0,y0,length,h,'white',CUT))
    for x,tab,i in pads:
        items.append(rect(x0+x+.15,y0+.2,tab-.3,h-.4,'#e4eeea'))
        items.append(f'<text transform="translate({f(x0+x+tab*.7)} {f(y0+h*.83)}) rotate(-90)" font-family="sans-serif" font-size="{min(2.6,tab*.65)}">L{i:02d}</text>')
    for x,kind in folds:
        items.append(line(x0+x,y0,x0+x,y0+h,FOLD,.22,{'ROOT':'2 1','HINGE':'.5 .8','RETURN':'2 .8 .5 .8'}[kind]))
    items+= [label(x0,y0+h+7,f'Front to back  /  flat length {f(length)} mm  /  strip height {f(h)} mm'),
             label(x0,y0+h+14,'CHECK ASSEMBLY LIMITS BEFORE FOLDING.' if issues else 'Green pads attach to side margins. Fold both strips inward as mirror images.')]
    return page(max(210,length+24),max(148,h+54),items,side+' bellows')


def preview(s,tiles):
    w,h=size(s)
    k=min(165/w,102/h)
    items=header('PAPER STAGE   /   Front elevation','First surface visible through the front sheet   /   clipped to sheet bounds')
    items.append(f'<g transform="translate(12 31) scale({f(k)})" shape-rendering="crispEdges">')
    items.append(rect(0,0,w,h,'#f5f5f5'))
    # One filled path per colour suppresses raster seams between equal-hit tiles.
    for i,layer in enumerate(s['layers']):
        commands=[]
        for x,y,a,b,hit in tiles:
            if i==hit:
                commands.append(f'M{f(x)} {f(y)}H{f(x+a)}V{f(y+b)}H{f(x)}Z')
        items.append(f'<path d="{" ".join(commands)}" fill="{layer["ink"]}"/>')
    items.append('</g>')
    ey=s['eye']
    items.append(label(12,142,f'EYE  ({f(ey["x_mm"])}, {f(ey["y_mm"])}) mm     /     DISTANCE  {f(ey["distance_mm"])} mm'))
    return page(210,150,items,'Front elevation')


def sideview(s):
    w,h=size(s)
    zs=list(depths(s))
    d=s['eye']['distance_mm']
    ey=s['eye']['y_mm']
    low=min(0,ey)
    k=min(175/(d+zs[-1]),91/(max(h,ey)-low))
    def at(z,y):
        return 16+(z+d)*k,34+(y-low)*k
    items=header('SIDE ELEVATION','Eye and sheet heights share one scale. Dotted rays bound the finite front sheet.')
    px,py=at(-d,ey)
    items.append(rect(px-1,py-1,2,2,BLACK))
    for y in (0,h):
        items.append(line(px,py,*at(0,y),'#878a81',.3,'1 1'))
    for i,z in enumerate(zs):
        items.append(line(*at(z,0),*at(z,h),s['layers'][i]['ink'],1.1))
    items.append(label(12,138,'DEPTH   '+'   /   '.join(f'L{i+1}: {f(z)}' for i,z in enumerate(zs))+' mm'))
    return page(210,148,items,'Side elevation')


def assembly(s):
    length,folds,pads=strip_plan(s)
    tab=pads[0][1]
    zs=list(depths(s))
    checks=span_checks(s)
    limited=any(span['status']!='clear' for span in checks)
    subtitle='FOLD LIMIT  /  Check listed spans before cutting. Contact values assume zero thickness.' if limited else 'Plan view at full depth. Fold clearance assumes zero thickness.'
    items=header('ASSEMBLY   /   Open profile',subtitle)
    k=min(168/zs[-1],4)
    for i,z in enumerate(zs):
        x=18+z*k
        items.append(line(x,34,x,55,s['layers'][i]['ink'],.9))
        items.append(line(x-.4,55,x-.4,55-min(12,tab*k),FOLD,.45))
        if i<len(zs)-1:
            items.append(line(x,55,18+zs[i+1]*k,55,FOLD,1))
    notes=['1   Cut each outline and remove white apertures. Preserve pale paper.',
           '2   Cut one strip per side. Score blue marks. Keep the numbered pads legible.',
           '3   At each intermediate layer, fold the tab tip back 180 degrees.',
           '4   Turn root creases 90 degrees. Glue the pad to its matching sheet margin.',
           ('5   Stop at first contact. For full closure, make the target span smaller than sheet width.' if limited
            else '5   Open the side spans flat for target spacing. To close, fold span middles inward.'),
           '6   Check the 20 mm scale before cutting. Paper thickness and glue need a test build.']
    for j,note in enumerate(notes):
        items.append(label(12,81+8*j,note,3))
    items.append(label(12,139,'TARGET GAPS   '+'   /   '.join(f(x['gap_before_mm']) for x in s['layers'][1:])+' mm'))
    for j, span in enumerate(checks):
        items.append(label(12,148+6*j,description(span),3,CUT if span['status']!='clear' else BLACK))
    return page(210,158+6*len(checks),items,'Assembly guide')
