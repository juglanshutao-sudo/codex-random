"""Print an assembly index with seam numbers and an isolated view for each join."""
from geometry import hull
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


def overview(root, outline, pieces, cert, rows):
    label(root,22,59,'Finished-face assembly index' if cert['kind']=='slicing' else 'Blocked region',23)
    label(root,22,81,f'{len(pieces)} patches  /  {len(rows)} joins' if cert['kind']=='slicing'
          else 'Highlighted patches admit no full separating seam.',12)
    pt = projection(outline,(22,104,576,199))
    colors = ['#d3e3ce','#eddbad','#efc9ac','#bbd4d0','#e4d8ba','#d9d2e6']
    spots = []
    for i,(k,poly) in enumerate(pieces.items()):
        color = colors[i%len(colors)] if cert['kind']=='slicing' else ('#efa98a' if k in cert['region'] else '#efede4')
        patch(root,poly,pt,color)
        x,y = pt(tuple(sum(v[j] for v in poly)/len(poly) for j in range(2)))
        # Keep the entire conservative label box inside its own convex patch.
        w = 1 + sum(11 if c in "WMmw" else 4 if c in "ilI" else 8 if c.isupper() else 7 for c in k)/2
        corners = [(x+dx,y+dy) for dx in (-w,w) for dy in (-7,7)]
        q = list(map(pt,poly))
        fits = all((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]) <= 0
                   for a,b in zip(q,q[1:]+q[:1]) for c in corners)
        spots.append((k,x,y,fits))
    # Crowded patterns get keyed locator cards with the label outside the pattern.
    keyed = len(pieces)>12 or any(not fit for _,_,_,fit in spots)
    badges = []
    for n,_,_,_,_,segment in rows:
        (x,y),(xx,yy) = map(pt,segment)
        badges.append((n,x+.38*(xx-x),y+.38*(yy-y)))
    if any((x-u)**2+(y-v)**2 < 19**2 for i,(_,x,y) in enumerate(badges) for _,u,v in badges[:i]):
        keyed = True
    if not keyed:
        for k,x,y,_ in spots:
            label(root,x,y+4,k,11,text_anchor='middle')
        for n,x,y in badges:
            svg_element(root,'circle',cx=x,cy=y,r=8.4,fill=INK)
            label(root,x,y+3.3,str(n),9,text_anchor='middle',style='fill:white')
    subtitle = 'Piece locators follow the join cards.' if keyed else 'Assembly reference • finished seam lines'
    label(root,22,332,'Sew joins in ascending order. Red lines mark the active seam.' if rows else
          ('Single patch. No seams.' if cert['kind']=='slicing' else 'See the JSON witness for each supporting line.'),12)
    label(root,22,351,subtitle+' • diagram scaled to fit',10)
    return keyed


def join_card(root, item, pieces, x, y):
    n,a,b,ls,rs,segment = item
    points = [p for k in ls+rs for p in pieces[k]]
    small = projection(points,(x+3,y+9,108,59))
    for group,shade in ((ls,'#e1cfac'),(rs,'#b7d2c2')):
        unit = hull(p for k in group for p in pieces[k])
        patch(root,unit,small,shade)
    (sx,sy),(ex,ey) = map(small,segment)
    svg_element(root,'line',x1=sx,y1=sy,x2=ex,y2=ey,stroke=RUST,stroke_width=3)
    label(root,x+123,y+21,f'JOIN {n}',10,font_weight='bold')
    label(root,x+123,y+39,a,min(13,145/(.88*len(a))),font_weight='normal')
    label(root,x+123,y+56,'+ '+b,min(13,145/(.88*(len(b)+2))))


def location(root, k, outline, pieces, x, y):
    pt = projection(outline,(x+3,y+9,108,59))
    patch(root,outline,pt,'#edece4')
    patch(root,pieces[k],pt,'#52826e',RUST)
    # A crosshair still locates an extremely thin or small patch on the overview.
    center = tuple(sum(v[j] for v in pieces[k])/len(pieces[k]) for j in range(2))
    cx,cy = pt(center)
    svg_element(root,'circle',cx=cx,cy=cy,r=3,stroke=RUST,fill='none',stroke_width=1)
    label(root,x+123,y+26,'PATCH',10,font_weight='bold')
    label(root,x+123,y+48,k,min(13,145/(.88*len(k))))


def pages(outline,pieces,cert):
    rows = steps(cert['tree']) if cert['kind']=='slicing' else []
    def page():
        root = Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':'0 0 620 877',
                              'width':'210mm','height':'297mm'})
        svg_element(root,'title').text='Seamorder | assembly sheet'
        svg_element(root,'rect',width=620,height=877,fill=PAPER)
        label(root,22,35,'SEAMORDER',15,font_weight='bold',letter_spacing='2')
        return root
    root=page()
    keyed=overview(root,outline,pieces,cert,rows)
    cards=[('join',r) for r in rows]
    if keyed:
        cards.extend(('piece',k) for k in pieces)
    result=[root]
    start=366
    for i,(kind,item) in enumerate(cards):
        if i>=10 and (i-10)%18==0:
            root=page()
            result.append(root)
            label(root,22,61,'Assembly cards',22)
            start=82
        slot=i if i<10 else (i-10)%18
        x,y=22+298*(slot%2),start+84*(slot//2)
        svg_element(root,'line',x1=x,y1=y,x2=x+275,y2=y,stroke='#b5bbae')
        if kind=='join':
            join_card(root,item,pieces,x,y)
        else:
            location(root,item,outline,pieces,x,y)
    for i,root in enumerate(result,1):
        label(root,22,851,f'Finished face  /  Sheet {i} of {len(result)}',11)
    return [tostring(root,encoding='unicode') for root in result]


def packet(pages):
    head = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Seamorder print packet</title>
<style>@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;background:#ddd}
main{width:210mm;height:297mm;margin:0 auto 4mm;background:white}
svg{display:block;width:100%;height:100%}@media print{body{background:white}
main{break-after:page;margin:0}main:last-child{break-after:auto}}</style>"""
    return head+''.join('<main>'+svg+'</main>' for svg in pages)+'</html>'


def write_pdf(destination, diagrams):
    """Render A4 vectors with Inkscape and combine pages with Poppler."""
    from pathlib import Path
    from tempfile import TemporaryDirectory
    import shutil
    import subprocess

    if not shutil.which('inkscape') or not shutil.which('pdfunite'):
        raise ValueError('PDF output requires Inkscape and Poppler pdfunite; use .svg or .html for the standard-library path')
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        page_files = []
        def run(command):
            proc = subprocess.run(command,capture_output=True,text=True)
            if proc.returncode:
                raise ValueError(f'{command[0]} failed: {proc.stderr[-350:]}')
        for index,svg in enumerate(diagrams):
            source = tmp/f'page-{index}.svg'
            target = source.with_suffix('.pdf')
            source.write_text(svg,encoding='utf-8')
            run(['inkscape',str(source),'--export-filename',str(target)])
            page_files.append(str(target))
        out = tmp/'packet.pdf'
        run(['pdfunite',*page_files,str(out)])
        destination.write_bytes(out.read_bytes())
