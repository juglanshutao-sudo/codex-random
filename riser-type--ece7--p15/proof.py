"""A static, self-contained optical proof from the millimetre plate files."""
from xml.etree import ElementTree as ET
from dataclasses import replace
from artwork import svg_d
from geometry import project


def node(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace('_','-'): str(v) for k,v in attrs.items()})


def rectangle(parent, x,y,w,h, fill, **attrs):
    return node(parent,'rect',x=x,y=y,width=w,height=h,fill=fill,**attrs)


def text(parent, x,y, string, size=14, color='#273d3a', **attrs):
    node(parent,'text',x=x,y=y,font_size=size,fill=color,**attrs).text=string


def polygon(parent, points, fill):
    return node(parent,'polygon',points=' '.join(f'{x:.5f},{y:.5f}' for x,y in points),
                fill=fill,stroke='#b9c1b4',stroke_width='.65')


def placed_scene(parent, bounds, eye, plates, suffix):
    # Back-to-front order also covers the obstructions introduced when the
    # witness eye differs from the design eye. All faces share a width.
    x,y,w,h = bounds
    plane = node(parent, 'svg',x=x,y=y,width=w,height=h)
    coords = []
    geometry = []
    for plate in plates:
        f=plate.face
        front = [project(f,eye,u,v) for u,v in ((0,0),(f.width,0),(f.width,f.rise),(0,f.rise))]
        back = replace(f,depth=f.depth+f.run)
        tread = [front[0],front[1],project(back,eye,f.width,0),project(back,eye,0,0)]
        geometry.append((front,tread))
        coords.extend(front+tread)
    xs,ys=zip(*coords)
    margin=16
    plane.set('viewBox',f'{min(xs)-margin} {min(ys)-margin} {max(xs)-min(xs)+2*margin} {max(ys)-min(ys)+2*margin}')
    for plate,(front,tread) in reversed(list(zip(plates,geometry))):
        f=plate.face
        if eye.height >= f.top:
            polygon(plane,tread,'#c6cdbf')
        polygon(plane,front,'#edeadf')
        cid=f'view-{suffix}-{f.index}'
        x0,y0,w0,h0=plate.clip
        px,py=project(f,eye,x0,y0)
        k=eye.distance/(eye.distance+f.depth)
        clip = node(node(plane,'defs'),'clipPath',id=cid)
        rectangle(clip,px,py,w0*k,h0*k,'black')
        group=node(plane,'g',clip_path=f'url(#{cid})')
        for ink in plate.inks:
            node(group,'path',d=svg_d(ink.mapped(lambda a,b: project(f,eye,a,b))),fill=ink.color,
                 fill_rule=ink.rule)


def proof_svg(path, name, faces, eye, witness, view, ink, plates):
    root=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 1400 820',
                    width='1400',height='820',attrib={'font-family':'DejaVu Sans, sans-serif'})
    ET.SubElement(root,'title').text=f'{name} | viewpoint and original art'
    rectangle(root,0,0,1400,820,'#f7f4ea')
    text(root,42,56,'RISER TYPE   /   PROJECTION PROOF',16,letter_spacing=2.5,font_weight=700)
    node(root,'line',x1=42,y1=77,x2=1358,y2=77,stroke='#64756a')
    text(root,42,147,name,55,font_family='Georgia, DejaVu Serif, serif')
    text(root,1358,135,f'{len(faces):02} RISERS   /   {faces[0].width:g} mm FLIGHT',17,
         text_anchor='end',letter_spacing=1)
    # Main image uses darker surround to distinguish the unprinted paper.
    rectangle(root,42,181,842,501,'#e0e4d9')
    placed_scene(root,(56,202,814,462),eye,plates,'design')
    rectangle(root,907,181,451,213,'#e7e5d9')
    x,y,w,h=view
    art=node(root,'svg',x=918,y=191,width=429,height=193,viewBox=f'{x} {y} {w} {h}')
    for layer in ink:
        node(art,'path',d=svg_d(layer),fill=layer.color,fill_rule=layer.rule)
    text(root,907,423,'Source artwork',19,font_weight=700)
    rectangle(root,907,453,451,229,'#dce1d5')
    placed_scene(root,(919,465,427,205),witness,plates,'witness')
    text(root,42,723,'Installed view',27,font_weight=700)
    text(root,42,756,f'Eye x {eye.x:g}   /   distance {eye.distance:g}   /   elevation {eye.height:g} mm',16)
    text(root,907,723,'Shifted viewpoint',23,font_weight=700)
    text(root,907,756,f'x {witness.x:g}   /   distance {witness.distance:g}   /   elevation {witness.height:g} mm',15)
    node(root,'line',x1=42,y1=782,x2=1358,y2=782,stroke='#849082')
    text(root,42,805,'All views are calculated from measured geometry.  Unprinted treads remain visible.',13)
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
