"""Print an assembly index with seam numbers and an isolated view for each join."""
from xml.etree.ElementTree import Element, SubElement, tostring

SANS = 'DejaVu Sans, sans-serif'
INK = '#23352c'
GREEN = '#286151'
RUST = '#97482b'
PAPER = '#fffdf7'


def svg_element(root, tag, **attrs):
    return SubElement(root, tag, {key.replace('_','-'):str(val) for key,val in attrs.items()})


def label(root, x, y, text, size, **attrs):
    svg_element(root,'text',x=x,y=y,font_size=size,font_family=SANS,fill=INK,**attrs).text = text


def steps(tree):
    rows = []
    def walk(node):
        if 'piece' in node:
            return [node['piece']], node['piece']
        (ls,a),(rs,b) = map(walk,node['children'])
        n = node['step']
        rows.append((n,a,b,ls,rs,node['seam']))
        return ls+rs, f'join {n}'
    walk(tree)
    return sorted(rows)


def projection(poly, box):
    x0,y0,w,h = box
    xs,ys = zip(*poly)
    dx,dy = max(xs)-min(xs),max(ys)-min(ys)
    scale = min(w/dx,h/dy)
    def point(p):
        return x0+(w-dx*scale)/2+(p[0]-min(xs))*scale, y0+(h-dy*scale)/2+(max(ys)-p[1])*scale
    return point


def patch(root,poly,project,fill,stroke=INK):
    coords = ' '.join(f'{x:.3f},{y:.3f}' for x,y in map(project,poly))
    svg_element(root,'polygon',points=coords,fill=fill,stroke=stroke,stroke_width=1.15)


def sheet(outline,pieces,cert):
    rows = steps(cert['tree']) if cert['kind']=='slicing' else []
    height = 368+84*((len(rows)+1)//2) if rows else 372
    root = Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':f'0 0 620 {height}',
                           'width':'190mm','height':f'{height*190/620:.2f}mm'})
    svg_element(root,'title').text = 'Seamorder | finished-face assembly index'
    svg_element(root,'rect',x=0,y=0,width=620,height=height,fill=PAPER)
    label(root,22,35,'SEAMORDER',15,font_weight='bold',letter_spacing='2')
    label(root,22,59,'Finished-face assembly index' if rows or cert['kind']=='slicing' else 'Blocked region',23)
    label(root,22,81,f'{len(pieces)} patches  /  {len(rows)} joins' if cert['kind']=='slicing'
          else 'Highlighted patches admit no full separating seam.',12)
    pt = projection(outline,(22,104,576,199))
    colors = ['#d3e3ce','#eddbad','#efc9ac','#bbd4d0','#e4d8ba','#d9d2e6']
    for i,(k,poly) in enumerate(pieces.items()):
        color = colors[i%len(colors)] if cert['kind']=='slicing' else ('#efa98a' if k in cert['region'] else '#efede4')
        patch(root,poly,pt,color)
        x,y = pt(tuple(sum(v[j] for v in poly)/len(poly) for j in range(2)))
        label(root,x,y+4,k,11,text_anchor='middle')
    for n,_,_,_,_,segment in rows:
        (x,y),(xx,yy) = map(pt,segment)
        cx,cy = x+.38*(xx-x),y+.38*(yy-y)
        svg_element(root,'circle',cx=cx,cy=cy,r=8.4,fill=INK)
        label(root,cx,cy+3.3,str(n),9,text_anchor='middle',style='fill:white')
    label(root,22,332,'Sew joins in ascending order. Each red line spans both units.' if rows else
          ('Single patch. No seams.' if cert['kind']=='slicing' else 'See the JSON witness for each line and its blocking patch.'),12)
    label(root,22,351,'Assembly reference • diagram scaled to fit • finished seam lines',10)
    for idx,(n,a,b,ls,rs,segment) in enumerate(rows):
        x,y = 22+298*(idx%2),366+84*(idx//2)
        svg_element(root,'line',x1=x,y1=y,x2=x+275,y2=y,stroke='#b5bbae')
        points = [p for k in ls+rs for p in pieces[k]]
        small = projection(points,(x+3,y+9,108,59))
        for group,shade in ((ls,'#e1cfac'),(rs,'#b7d2c2')):
            for k in group:
                patch(root,pieces[k],small,shade)
        (sx,sy),(ex,ey) = map(small,segment)
        svg_element(root,'line',x1=sx,y1=sy,x2=ex,y2=ey,stroke=RUST,stroke_width=3)
        label(root,x+123,y+21,f'JOIN {n}',10,font_weight='bold')
        label(root,x+123,y+39,a,13)
        label(root,x+123,y+56,'+ '+b,13)
    return tostring(root,encoding='unicode')
