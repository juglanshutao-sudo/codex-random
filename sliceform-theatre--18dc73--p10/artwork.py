"""Orthographic Z-buffer renderer of the cut paths, and illustrated assembly cards."""
from math import sin, cos, radians, ceil
from pathlib import Path
import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageFilter
from geometry import PRESETS

PAPER = '#f3f0e6'
INK = '#232d28'
MUTED = '#52625b'
sa,ca,st,ct = sin(radians(28)),cos(radians(28)),sin(radians(22)),cos(radians(22))


def font(size, kind='sans'):
    face = {'sans':'DejaVuSans.ttf', 'serif':'DejaVuSerif.ttf','mono':'DejaVuSansMono.ttf'}[kind]
    return ImageFont.truetype(face, size)


def project(p, elevation=0):
    pts = np.array(p.polygon)
    u,z = pts[:,0], pts[:,1]+elevation
    x,y = (u,p.station) if p.family == 'A' else (p.station,u)
    return np.array([ca*x+sa*y, st*(sa*x-ca*y)-ct*z]).T


def image_of(shape, all_parts, visible, size, raised=None, shadow=True):
    """Screen depth is recovered independently on the plane of each paper part."""
    w,h = size
    elevations = {raised: 11} if raised else {}
    projected = [project(p,elevations.get(p.id,0)) for p in all_parts]
    bbox = np.vstack(projected)
    small,big = bbox.min(0),bbox.max(0)
    factor = min(w*.90/(big[0]-small[0]),h*.88/(big[1]-small[1]))
    origin = np.array([w/2,h*.49])-(small+big)/2*factor
    im = Image.new('RGB',size,PAPER)
    if shadow:
        shade = Image.new('RGBA',size)
        pen = ImageDraw.Draw(shade)
        pen.ellipse((w*.18,h*.82,w*.83,h*.91), fill=(71,56,31,49))
        shade = shade.filter(ImageFilter.GaussianBlur(max(2,w*.032)))
        im.paste(shade, mask=shade.getchannel('A'))
    rgb = np.array(im)
    depth = np.full((h,w),-np.inf)
    for p,pts in zip(all_parts,projected):
        if p.id not in visible:
            continue
        points = pts*factor+origin
        x0,y0 = np.maximum(0,np.floor(points.min(0))-3).astype(int)
        x1,y1 = np.minimum([w,h],np.ceil(points.max(0))+4).astype(int)
        box = (x1-x0,y1-y0)
        coords = [tuple(v) for v in points-[x0,y0]]
        mask = Image.new('L',box)
        pen = ImageDraw.Draw(mask)
        pen.polygon(coords, fill=150)
        pen.line(coords+[coords[0]],fill=255,width=max(1,int(w/400)))
        coverage = np.array(mask)
        sy,sx = np.ogrid[y0:y1,x0:x1]
        U = (sx+.5-origin[0])/factor
        V = (sy+.5-origin[1])/factor
        if p.family == 'A':
            lateral = sa*(U-sa*p.station)/ca-ca*p.station
        else:
            lateral = sa*p.station-ca*(U-ca*p.station)/sa
        Z = (st*lateral-V)/ct
        D = ct*lateral+st*Z
        patch = depth[y0:y1,x0:x1]
        hit = (coverage>0)&(D>=patch)
        patch[hit] = D[hit]
        color = np.array(ImageColor.getrgb(PRESETS[shape][5 if p.family=='A' else 6]))
        if p.id == raised:
            color = np.array([221,123,54])
        lower, upper = min(z for _,z in p.polygon), max(z for _,z in p.polygon)
        light = (.87+.15*np.clip((Z-lower)/max(upper-lower,1),0,1))
        face = np.clip(light[:,:,None]*color,0,255).astype(np.uint8)
        face[coverage==255] = np.clip(color*.56+14,0,255).astype(np.uint8)
        rgb[y0:y1,x0:x1][hit] = face[hit]
    return Image.fromarray(rgb)


def sheet_art(shape, aa, bb, joins, target, settings):
    parts = aa+bb
    W,H = 1080,840
    poster = Image.new('RGB',(W,H),PAPER)
    draw = ImageDraw.Draw(poster)
    name,serial = PRESETS[shape][3:5]
    draw.text((48,33),'SLICEFORM THEATRE',font=font(23,'mono'),fill=INK)
    draw.text((1030,35),f'PLATE   {serial} / 03',font=font(18,'mono'),fill=MUTED,anchor='ra')
    draw.line((48,83,1032,83),fill=MUTED,width=2)
    draw.text((45,95),name,font=font(80,'serif'),fill=INK)
    slogan = {'pear':'Broad shoulders, a narrow crown.', 'fish':'A pinched tail opens into a fan.', 'ridge':'Three summits share one foothill.'}[shape]
    draw.text((49,202),slogan,font=font(23),fill=MUTED)
    im = image_of(shape,parts,{p.id for p in parts},(915,482))
    poster.paste(im,((W-im.width)//2,246))
    draw.line((48,736,1032,736),fill=MUTED,width=2)
    for x,label,value in [(48,'PAPER PARTS',str(len(parts))),(344,'PAIRED SLOTS',str(len(joins))),(681,'STATION PITCH',f'{settings["spacing"]:g} mm')]:
        draw.text((x,756),label,font=font(16,'mono'),fill=MUTED)
        draw.text((x,779),value,font=font(32,'serif'),fill=INK)
    poster.save(target/'portrait.png',optimize=True)
    columns = 3
    rows = ceil((len(bb)+1)/columns)
    steps = Image.new('RGB',(1050,160+rows*252+55),PAPER)
    draw = ImageDraw.Draw(steps)
    draw.text((32,20),f'{name} / Assembly',font=font(44,'serif'),fill=INK)
    draw.text((34,90),'Hold A plates parallel at the listed stations. Lower each orange B plate vertically.',font=font(20),fill=MUTED)
    draw.text((34,120),'View from the A01 side. In each frame the incoming plate starts 11 mm above its seat.',font=font(17),fill=MUTED)
    for i in range(len(bb)+1):
        x,y = i%columns*350,i//columns*252+157
        part = bb[i-1].id if i else None
        visible = {p.id for p in aa+bb[:i]}
        art = image_of(shape,parts,visible,(332,194),part,False)
        steps.paste(art,(x+9,y))
        draw.line((x+18,y+195,x+328,y+195),fill='#a0a69d')
        instruction = f'{i:02d}   Lower {part}' if i else '00   Position A plates'
        draw.text((x+18,y+203),instruction,font=font(20,'mono'),fill=INK)
    draw.text((32,steps.height-40),'Seat the final plate. Keep the A plates supported until all B plates are in place.',font=font(17),fill=MUTED)
    steps.save(target/'assembly.png',optimize=True)
