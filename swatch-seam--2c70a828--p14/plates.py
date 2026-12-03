"""Press sheets and a coordinate witness. All unannotated art stays lossless."""
from math import ceil, floor
from PIL import Image, ImageDraw, ImageFont
import numpy as np

PAPER='#f5f1e7'
INK='#1d3434'
SUB='#425854'
ORANGE='#ac442e'
ACCENT=(255,87,45)


def label(draw,xy,s,size=20,color=INK):
    draw.text(xy,str(s),fill=color,font=ImageFont.load_default(size=size))


def panel(sheet,image,box):
    x,y,w,h=box
    im=Image.fromarray(image) if isinstance(image,np.ndarray) else image
    fit=min(w/im.width,h/im.height)
    resized=im.resize((max(1,round(im.width*fit)),max(1,round(im.height*fit))),Image.Resampling.NEAREST)
    px,py=x+(w-resized.width)//2,y+(h-resized.height)//2
    sheet.paste(resized,(px,py))
    return px,py,resized.width/im.width,resized.height/im.height


def outline(rgb,mask):
    a=rgb.copy()
    a[mask]=ACCENT
    return a


def proof(name,src,rgb,marked,straight,cfg,n,stats):
    sheet=Image.new('RGB',(1140,900),PAPER)
    d=ImageDraw.Draw(sheet)
    label(d,(42,24),'SWATCH SEAM   /   PRINT STUDIES',17,SUB)
    title_font=ImageFont.load_default(size=44)
    if not name.isascii():
        for font in ('NotoSansCJK-Regular.ttc','DejaVuSans.ttf'):
            try:
                title_font=ImageFont.truetype(font,44)
                break
            except OSError:
                continue
    title=name
    while len(title)>1 and d.textlength(title,font=title_font)>735:
        title=title[:-1]
    d.text((42,48),title,font=title_font,fill=INK)
    label(d,(827,38),f'SEED  {cfg.seed}',20)
    label(d,(827,66),f'{cfg.width} x {cfg.height} px   /   {n} blocks',18,SUB)
    d.line((42,114,1098,114),fill=INK,width=2)
    panel(sheet,rgb,(42,140,666,414))
    panel(sheet,src,(748,143,156,156))
    label(d,(924,154),'Source',24)
    label(d,(924,194),f'{src.shape[1]} x {src.shape[0]} px',17,SUB)
    label(d,(924,220),f'block   {cfg.block}',17,SUB)
    label(d,(924,246),f'overlap   {cfg.overlap}',17,SUB)
    panel(sheet,marked,(748,328,350,212))
    label(d,(42,565),'Quilted edition',24)
    label(d,(748,565),'Final block boundaries',20)
    d.line((42,614,1098,614),fill=INK)
    # Select the crop with largest summed edition difference on a regular grid.
    h,w=rgb.shape[:2]
    side=min(80,h,w)
    diff=np.abs(rgb.astype(np.int16)-straight).sum(axis=2)
    positions=[(int(diff[y:y+side,x:x+side].sum()),x,y)
               for y in set(range(0,h-side+1,side))|{h-side}
               for x in set(range(0,w-side+1,side))|{w-side}]
    _,x,y=max(positions)
    match_ticks(sheet,[rgb[y:y+side,x:x+side],straight[y:y+side,x:x+side]],
               [(42,648,176,176),(244,648,176,176)])
    label(d,(42,836),'Dynamic seam',19)
    label(d,(244,836),'Straight seam',19)
    label(d,(464,652),'Cut comparison',31)
    label(d,(464,704),f'Same {side} px detail at ({x}, {y}), same selected blocks.',21,SUB)
    label(d,(464,746),'Mean RGB jump across final block edges',19,SUB)
    first,second=(stats[k]['mean_abs_channel_jump'] for k in ('dynamic','straight'))
    values='No edges' if first is None else f'{first:.2f} dynamic     /     {second:.2f} straight'
    label(d,(464,778),values,26)
    return sheet


def witness(src,img,x,y,sx,sy,record,i):
    sheet=Image.new('RGB',(980,560),PAPER)
    d=ImageDraw.Draw(sheet)
    label(d,(32,22),'SWATCH SEAM   /   PIXEL WITNESS',18,SUB)
    label(d,(32,52),f'Block {i:03d}',39)
    d.line((32,113,948,113),fill=INK,width=2)
    dx,dy,ox,oy,b=record
    for data,box,point,origin,title in [
        (img,(32,140,492,308),(x,y),(dx,dy),'Edition'),
        (src,(558,140,390,308),(sx,sy),(ox,oy),'Source')]:
        px,py,kx,ky=panel(sheet,data,box)
        ax,ay=origin
        h,w=data.shape[:2]
        # Cover every display cell intersected by the source rectangle.
        left, top = floor(ax*kx), floor(ay*ky)
        right = max(left, ceil(min(w, ax+b)*kx)-1)
        bottom = max(top, ceil(min(h, ay+b)*ky)-1)
        d.rectangle((px+left, py+top, px+right, py+bottom), outline='#ff7841', width=2)
        a,c=point
        cx,cy=round(px+(a+.5)*kx),round(py+(c+.5)*ky)
        d.ellipse((cx-6,cy-6,cx+6,cy+6),outline='#ffffff',width=3)
        d.ellipse((cx-8,cy-8,cx+8,cy+8),outline='#182827',width=2)
        label(d,(box[0],462),f'{title}  ({a}, {c})',25)
    label(d,(32,514),f'RGB {tuple(int(v) for v in img[y,x])}   /   orange outlines show the placed and sampled block.',18,SUB)
    return sheet


def protection_proof(name,src,mask,art,base,marked,stats):
    """A print folio with the registered mask and a paired unpainted detail."""
    sheet=Image.new('RGB',(1140,930),PAPER)
    d=ImageDraw.Draw(sheet)
    label(d,(42,32),'SWATCH SEAM   /   STENCIL EDITION',18,SUB)
    label(d,(42,65),'Motif protection',43)
    d.line((42,132,1098,132),fill=INK,width=2)
    panel(sheet,art,(42,152,692,410))
    panel(sheet,src,(780,152,145,145))
    panel(sheet,mask,(942,152,145,145))
    label(d,(780,313),'Source',19)
    label(d,(942,313),'Stencil',19)
    panel(sheet,marked,(780,360,307,198))
    label(d,(42,577),'Protected edition',24)
    label(d,(780,577),'Visible block edges',19)
    d.line((42,632,1098,632),fill=INK)
    h,w=art.shape[:2]
    side=min(64,h,w)
    diff=np.abs(art.astype(np.int16)-base).sum(axis=2)
    points=[(int(diff[y:y+side,x:x+side].sum()),x,y)
            for y in set(range(0,h-side+1,side))|{h-side}
            for x in set(range(0,w-side+1,side))|{w-side}]
    _,x,y=max(points)
    crops=[im[y:y+side,x:x+side] for im in (base,art)]
    boxes=[(42,670,180,180),(256,670,180,180)]
    match_ticks(sheet,crops,boxes)
    label(d,(42,867),'Unguided',19)
    label(d,(256,867),'Protected',19)
    label(d,(480,676),'Edges touching a painted motif',28)
    for row,key in enumerate(('unguided','guided')):
        metric=stats[key]
        label(d,(480,734+row*40),f"{key.capitalize()}   {metric['touching_painted']} / {metric['all_edges']}",23)
    label(d,(480,848),f'Same blocks and crop at ({x}, {y}).',19,SUB)
    return sheet


def match_ticks(sheet,crops,boxes):
    """Tick the same point of maximum RGB disagreement outside both windows."""
    diff=np.abs(crops[0].astype(np.int16)-crops[1]).sum(axis=2)
    y,x=np.unravel_index(int(diff.argmax()),diff.shape)
    d=ImageDraw.Draw(sheet)
    for crop,box in zip(crops,boxes):
        px,py,kx,ky=panel(sheet,crop,box)
        if diff[y,x]:
            cx=px+int((x+.5)*kx)
            cy=py+int((y+.5)*ky)
            d.line((cx,py-8,cx,py-2),fill=ORANGE,width=3)
            d.line((px-8,cy,px-2,cy),fill=ORANGE,width=3)
