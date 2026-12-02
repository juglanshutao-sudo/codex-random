"""A4 shelf layout. Vector paths remain in the geometry model's millimetres."""
from xml.etree.ElementTree import Element, SubElement, ElementTree

NEAR_INK = '#704529'

def put(parent,tag,**attrs):
    return SubElement(parent,tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})

def text(parent,x,y,value,size=3,color='#384643',**attrs):
    put(parent,'text',x=x,y=y,font_size=size,fill=color,font_family='DejaVu Sans, sans-serif',**attrs).text=value


def scale_bar(root):
    put(root,'path',id='scale-50mm',d='M 10 282 V 285 M 10 284 H 60 M 60 282 V 285',stroke='#132420',stroke_width='.25',fill='none')
    text(root,64,285,'50 mm after printing',3)


def placement_sheet(parts, target, title, settings):
    root = Element('svg',{'xmlns':'http://www.w3.org/2000/svg','width':'210mm','height':'297mm','viewBox':'0 0 210 297'})
    text(root,12,14,'SLICEFORM THEATRE   /   ASSEMBLY',3)
    text(root,12,27,title+' / A placement',6)
    text(root,12,38,'Top view  ·  Position each upright A plate on its full-length centre line.',3.25)
    text(root,12,46,'Face the printed A IDs towards the viewer. The top slots point upward.',3.25)
    put(root,'line',x1=12,y1=53,x2=198,y2=53,stroke='#71847b',stroke_width='.22')
    text(root,12,63,'B plates: slots down, printed B face towards RIGHT.',3.4)
    text(root,12,70,'Point each NEAR arrow (N on small strips) towards the viewer on the A01 side.',3.4)
    mid = 150
    rear, front = mid-parts[-1].station, mid-parts[0].station
    put(root,'line',x1=105,y1=rear-4,x2=105,y2=front+5,stroke='#728778',stroke_width='.22',stroke_dasharray='1.2 1.2')
    text(root,105,rear-10,'FAR SIDE',3.1,text_anchor='middle')
    pitch = settings['spacing']
    label_size = min(3.2,pitch*.49)
    for part in parts:
        y = mid-part.station
        put(root,'line',id='station-'+part.id,x1=105-part.extent,x2=105+part.extent,
            y1=y,y2=y,stroke='#264b42',stroke_width='.35')
        text(root,107,y-label_size*.35,f'{part.id}   {part.station:+g} mm',label_size)
    # In plan view decreasing model y runs down the page, towards the viewer.
    put(root,'polygon',points=f'103.6,{front+5} 106.4,{front+5} 105,{front+7.5}',fill=NEAR_INK)
    text(root,105,front+14,'NEAR   /   VIEWER   /   STAND HERE',3.3,color=NEAR_INK,text_anchor='middle')
    text(root,12,247,'LEFT   /   B01 side',3.3)
    text(root,198,247,'RIGHT   /   increasing B stations',3.3,text_anchor='end')
    text(root,12,258,f'A centres: {pitch:g} mm apart. The dashed line crosses the centre slot of every A plate.',3.1)
    text(root,12,266,'Print at 100%. Keep this sheet flat and use supports until the B plates are seated.',3.1)
    scale_bar(root)
    ElementTree(root).write(target/'placement.svg',encoding='utf-8',xml_declaration=True)


def clear_band(chain, x0, x1):
    """All contour elevations above the entire horizontal ink footprint."""
    values=[]
    for (x,z),(u,w) in zip(chain,chain[1:]):
        if min(x,u) > x1 or max(x,u) < x0:
            continue
        if x == u:
            values.extend((z,w))
        else:
            for k in (max(min(x,u),x0), min(max(x,u),x1)):
                values.append(z+(w-z)*(k-x)/(u-x))
    return values


def near_label(limits, centres, id_x, id_z, id_size, id_half):
    """Fit a left-pointing pennant and NEAR inside a retained portion of a B strip."""
    # Keep the same directional sign on small strips; the sheet legend expands N to NEAR.
    for word, size, em in [('NEAR',2.3,2.80),('NEAR',2.0,2.80),('NEAR',1.7,2.80),
                           ('N',2.0,.80),('N',1.7,.80)]:
        length = .9*size + .60 + em*size
        for centre in centres:
            strip = limits(centre, length/2+.70)
            if strip is None:
                continue
            low, high = strip[0]+.70, strip[1]-.70
            allowed = [(low, high)]
            if abs(centre-id_x) < length/2+id_half+.75:
                allowed = [(low,min(high,id_z-.25*id_size-.75)),
                           (max(low,id_z+.95*id_size+.75),high)]
            for lo,hi in allowed:
                if hi-lo >= 1.22*size:
                    baseline = (lo+hi)/2-.35*size
                    return centre-length/2,baseline,size,word
    return None


def annotations(part, pitch):
    """Find retained type and a level witness with clearance to the actual slot walls."""
    mid = max(range(len(part.polygon)),key=lambda i:part.polygon[i][0])
    top, bottom = part.polygon[:mid+1], part.polygon[mid+1:]
    def limits(center, half_width):
        x0,x1=center-half_width,center+half_width
        if x0 <= -part.extent or x1 >= part.extent:
            return None
        return max(clear_band(bottom,x0,x1)),min(clear_band(top,x0,x1))

    # Try inter-station centres first, then intermediate sites for narrow stock.
    spans = [-part.extent]+[.5*(a+b) for a,b,_ in part.slots]+[part.extent]
    centres = [(a+b)/2 for a,b in zip(spans, spans[1:])]
    centres.extend(x/2 for x in range(-int(2*part.extent),int(2*part.extent)+1))
    preferred = sorted(dict.fromkeys(centres),key=lambda x:abs(x+pitch/2))
    near_centres = sorted(preferred,key=lambda x:abs(x+.50*part.extent)) if part.family == 'B' else []
    mark = None
    if part.family == 'A':
        for size in (2.8,2.0,1.4):
            for x in sorted(preferred,key=lambda x:abs(x-pitch/2)):
                strip=limits(x,size/2+.6)
                if strip and strip[0]+.62 <= 1.5 <= strip[1]-.62:
                    mark=(x-size/2,x+size/2)
                    break
            if mark:
                break
        if mark is None:
            raise ValueError(f'{part.id}: insufficient paper around the common 1.5 mm datum')
    for size in (2.3,2.0,1.7):
        half_width = size*len(part.id)*.40
        for x in preferred:
            strip = limits(x,half_width+.65)
            if not strip:
                continue
            lo,hi=strip[0]+.65,strip[1]-.65
            # Use a conservative font box around the baseline. Keep the
            # common-level witness clear of that box, also on dense patterns.
            spans_z = [(lo,hi)]
            if mark and x+half_width >= mark[0]-.8 and x-half_width <= mark[1]+.8:
                spans_z = [(lo,min(hi,.65)),(max(lo,2.35),hi)]
            for low,high in sorted(spans_z,key=lambda v:v[1]-v[0],reverse=True):
                if high-low >= 1.35*size:
                    baseline = (low+high)/2-.4*size
                    if part.family == 'A':
                        return x,baseline,size,mark,None
                    near = near_label(limits,near_centres,x,baseline,size,half_width)
                    if near is not None:
                        return x,baseline,size,None,near
    if part.family == 'B':
        raise ValueError(f'{part.id}: no room for both the retained ID and NEAR arrow; adjust geometry')
    raise ValueError(f'{part.id}: insufficient space for a readable retained ID; adjust geometry')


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
            x_id,z_id,size,mark,near = annotations(p,settings['spacing'])
            text(root,ox+x_id,oy-z_id,p.id,size,id='retained-'+p.id,text_anchor='middle')
            if mark is not None:
                put(root,'line',x1=ox+mark[0],x2=ox+mark[1],y1=oy-1.5,y2=oy-1.5,
                    stroke='#45645b',stroke_width='.24',**{'class':'witness','data-plate':p.id})
            if near is not None:
                x,z,size,word = near
                left, baseline = ox+x, oy-z
                back = left+.90*size
                centre = baseline-.36*size
                marker = put(root,'g',id='orientation-'+p.id)
                put(marker,'polygon',points=f'{left:.4f},{centre:.4f} {back:.4f},{centre-.37*size:.4f} {back:.4f},{centre+.37*size:.4f}',fill=NEAR_INK)
                text(marker,back+.60,baseline,word,size,color=NEAR_INK)
            desc = 'top opens' if p.family == 'A' else 'bottom opens'
            text(root,lx,ly,f'{p.id}  /  {p.station:+g} mm  /  {desc}',2.9)
        text(root,10,268,'A: level the short marks. B: slots down, printed face RIGHT; the NEAR (N) arrow points towards the viewer.',2.8)
        text(root,10,274,f'Print A4 at 100%. Cut along outlines. Card {settings["thickness"]:g} mm   /   slot {settings["clearance"]+settings["thickness"]:g} mm.',3.1)
        scale_bar(root)
        ElementTree(root).write(target/f'cut-{n:02d}.svg',encoding='utf-8',xml_declaration=True)
    return len(pages)
