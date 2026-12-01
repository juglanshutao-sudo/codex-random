"""A4 shelf layout. Vector paths remain in the geometry model's millimetres."""
from xml.etree.ElementTree import Element, SubElement, ElementTree

def put(parent,tag,**attrs):
    return SubElement(parent,tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})

def text(parent,x,y,value,size=3,color='#384643',**attrs):
    put(parent,'text',x=x,y=y,font_size=size,fill=color,font_family='DejaVu Sans, sans-serif',**attrs).text=value


def write_sheets(parts, target, title, settings):
    pages = [[]]
    x,y,row = 0,0,0
    for p in parts:
        lo,hi = min(z for _,z in p.polygon),max(z for _,z in p.polygon)
        w,h = 2*p.extent, hi-lo
        if w>190 or h+10>230:
            raise ValueError(f'{p.id} exceeds A4 printable area')
        if x+w>190:
            x,y,row = 0,y+row,0
        if y+h+10>230:
            pages.append([]); x,y,row = 0,0,0
        pages[-1].append((p,10+x+p.extent,34+y+hi,10+x,34+y+h+4))
        x += w+6
        row = max(row,h+11)
    for n, items in enumerate(pages,1):
        root = Element('svg',{'xmlns':'http://www.w3.org/2000/svg','width':'210mm','height':'297mm','viewBox':'0 0 210 297'})
        text(root,10,12,'SLICEFORM THEATRE   /   CUTTING SHEET',3)
        text(root,10,22,title,6)
        text(root,199,19,f'{n:02d} / {len(pages):02d}',4,text_anchor='end')
        put(root,'path',d='M 10 26 H 200',stroke='#71847b',stroke_width='.18')
        for p,ox,oy,lx,ly in items:
            d = 'M '+' L '.join(f'{u+ox:.4f},{oy-z:.4f}' for u,z in p.polygon)+' Z'
            put(root,'path',id=p.id,d=d,fill='none',stroke='#132420',stroke_width='.15',stroke_linejoin='round')
            # Put the retained ID halfway between stations, away from both slot walls.
            points = p.polygon
            left = -settings["spacing"]/2
            crossings = []
            for (u,z),(v,k) in zip(points,points[1:]+points[:1]):
                if min(u,v) < left <= max(u,v):
                    crossings.append(z+(k-z)*(left-u)/(v-u))
            if len(crossings)>=2:
                text(root,ox+left,oy-(max(crossings)+min(crossings))/2+1,p.id,2.3,text_anchor='middle')
                if p.family == 'A' and min(crossings)<1.5<max(crossings):
                    # Alignment witness on the opposite side of the retained ID.
                    put(root,'path',d=f'M {ox+left-1.4:.4f} {oy-1.5:.4f} h 2.8',
                        stroke='#71847b',stroke_width='.16',fill='none')
            desc = 'top opens' if p.family == 'A' else 'bottom opens'
            text(root,lx,ly,f'{p.id}  /  {p.station:+g} mm  /  {desc}',2.9)
        text(root,10,268,'A plates: align the short inner marks horizontally. On each piece, stations increase to the right.',2.8)
        text(root,10,274,f'Print A4 at 100%. Cut along outlines. Card {settings["thickness"]:g} mm   /   slot {settings["clearance"]+settings["thickness"]:g} mm.',3.1)
        put(root,'path',id='scale-50mm',d='M 10 282 V 285 M 10 284 H 60 M 60 282 V 285',stroke='#132420',stroke_width='.25',fill='none')
        text(root,64,285,'50 mm after printing',3)
        ElementTree(root).write(target/f'cut-{n:02d}.svg',encoding='utf-8',xml_declaration=True)
    return len(pages)
