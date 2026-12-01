"""Offline catacaustic print and animation renderer."""
import argparse
import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

from optics import first_hit_distances, intersections, mirror, reflect


def number(x, lo, hi):
    return type(x) in (int, float) and math.isfinite(x) and lo <= x <= hi


def load_recipe(path):
    try:
        r = json.loads(path.read_text(encoding='utf-8'))
        m, s = r['mirror'], r['source']
        def require(ok, msg):
            if not ok:
                raise ValueError(msg)
        require(all(isinstance(r[k], str) and 0 < len(r[k]) <= n for k,n in [('plate',6),('title',20),('subtitle',65)]), 'invalid plate text')
        require(type(r['seed']) is int and 0 <= r['seed'] < 2**32, 'seed outside uint32')
        require(len(m['axes']) == 2 and all(number(x,.05,5) for x in m['axes']), 'invalid axes')
        require(len(m['modes']) <= 8 and all(len(v)==3 and type(v[0]) is int and 1<=v[0]<=16 and number(v[1],-.8,.8) and number(v[2],-360,360) for v in m['modes']) and sum(abs(v[1]) for v in m['modes']) < .95, 'invalid Fourier modes')
        a, b = m['aperture']
        require(number(a,-720,720) and number(b,-720,720) and .1<=b-a<=360, 'aperture must span 0.1 to 360 degrees')
        require(s['kind'] in ('point','parallel') and number(s['radius'],0,8) and number(s['angle'],-720,720) and number(s['swing'],0,180), 'invalid source')
        require(type(r.get('stop_at_mirror',False)) is bool, 'stop_at_mirror must be true or false')
        require(number(r['reach'],.05,10) and number(r['shutter'],0,90), 'invalid ray reach or shutter')
        cx,cy,span,tilt = r['view']
        require(number(cx,-8,8) and number(cy,-8,8) and number(span,.2,16) and number(tilt,-720,720), 'invalid view')
        require(len(r['inks']) == 3 and all(isinstance(c,str) and len(c)==7 and c[0]=='#' for c in [*r['inks'],r['base']]), 'use three #RRGGBB inks and one base')
        for c in [*r['inks'],r['base']]:
            ImageColor.getrgb(c)
        return r
    except (KeyError, TypeError, IndexError, ValueError, OverflowError) as exc:
        raise ValueError(f'invalid recipe {path}: {exc}') from exc


def project(points, view, w, h):
    cx,cy,span,angle = view
    c,s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
    matrix = np.array([[c,-s],[-s,-c]])
    return (points - [cx,cy]) @ matrix * (w/span) + [w/2,h/2]


def deposit(raster, coords, weight):
    """Bilinear deposition into an exposure channel; drop samples outside the paper."""
    h,w = raster.shape
    p = coords.reshape(-1,2)
    weights = np.broadcast_to(weight, coords.shape[:-1]).ravel()
    inside = np.isfinite(p).all(axis=1) & (p[:,0]>=0) & (p[:,0]<w-1) & (p[:,1]>=0) & (p[:,1]<h-1)
    x,y = p[inside].T
    weights = weights[inside]
    i,j = x.astype(int), y.astype(int)
    fx,fy = x-i, y-j
    for off,scale in [(0,(1-fx)*(1-fy)),(1,fx*(1-fy)),(w,(1-fx)*fy),(w+1,fx*fy)]:
        np.add.at(raster.ravel(), j*w+i+off, scale*weights)


def field(r, width, phase):
    h = round(width*.87)
    light = np.zeros((h,width,3),dtype=np.float32)
    count = max(240,round(width*.88))
    t = np.deg2rad(np.linspace(*r['mirror']['aperture'],count))
    p,tan = mirror(t,r['mirror'])
    if r.get('stop_at_mirror',False):
        collision_mesh,_ = mirror(np.linspace(t[0],t[-1],2*count-1),r['mirror'])
    px = project(p,r['view'],width,h)
    center = r['source']['angle'] + r['source']['swing']*np.sin(2*np.pi*phase)
    rng = np.random.default_rng(r['seed'])
    # An etched aperture modulates adjacent ray families at three spatial scales.
    offset = rng.uniform(0,2*np.pi,3)
    u = np.linspace(0,1,count)
    transmission = .16+.84*(.5+.5*np.cos(2*np.pi*(7*u+1.2*np.sin(7*u))+offset[0]))**2
    transmission *= .45+.55*(.5+.5*np.cos(2*np.pi*31*u+offset[1]))
    transmission *= .8+.2*np.cos(2*np.pi*113*u+offset[2])
    length_px = r['reach']*width/r['view'][2]
    steps = max(16,math.ceil(length_px*1.3))
    dist = (np.arange(steps)+.5)/steps
    # Taper the exposure before the finite path ends; no tone normalization per frame.
    fade = np.minimum(1,(1-dist)*4)**2 * np.exp(-.85*dist)
    for channel, delta in enumerate([-.5,0,.5]):
        direction = reflect(p,tan,dict(r['source'],angle=center+r['shutter']*delta))
        limit = np.full(count,r['reach'])
        if r.get('stop_at_mirror',False):
            limit = first_hit_distances(p,direction,collision_mesh,r['reach'])
        end = project(p+r['reach']*direction,r['view'],width,h)
        ink = np.array(ImageColor.getrgb(r['inks'][channel]))/255
        layer = np.zeros((h,width),dtype=np.float32)
        for a in range(0,count,64):
            points = px[a:a+64,None,:]+(end-px)[a:a+64,None,:]*dist[None,:,None]
            visible = r['reach']*dist[None,:] <= limit[a:a+64,None]
            deposit(layer,points,visible*transmission[a:a+64,None]*fade*length_px/steps*.37)
        q = project(intersections(p,direction,limit),r['view'],width,h)
        deposit(layer,q,np.full(len(q),.36))
        light += layer[:,:,None]*ink
    # Warm paper fog, a slight chemical grain fixed between animation frames.
    base = np.array(ImageColor.getrgb(r['base']))
    yy,xx = np.ogrid[-1:1:h*1j,-1:1:width*1j]
    fog = 4*np.maximum(0,1-(xx*.75)**2-yy**2) + rng.normal(0,.9,(h,width))
    arr = base + fog[:,:,None] + (255-base)*(1-np.exp(-light*.81))
    return Image.fromarray(np.uint8(np.clip(arr,0,255))), center


def font(size, face):
    names = {'serif':'DejaVuSerif.ttf','mono':'DejaVuSansMono.ttf','sans':'DejaVuSans.ttf'}
    try:
        return ImageFont.truetype(names[face],size)
    except OSError:
        return ImageFont.load_default(size=size)


def compose(r,width,phase=0):
    panel,angle = field(r,width,phase)
    unit = width/1000
    def px(v): return round(v*unit)
    sheet = Image.new('RGB',(width,px(1160)), '#ede9de')
    draw = ImageDraw.Draw(sheet)
    compact = width <= 480
    def txt(x,y,s,size,face='mono',fill='#322f2a',anchor='lt',available=None):
        size = max(5,px(size))
        f = font(size,face)
        if available is not None:
            limit = px(available)
            while size > 1:
                left,_,right,_ = f.getbbox(s)
                if right-left <= limit:
                    break
                size -= 1
                f = font(size,face)
        draw.text((px(x),px(y)),s,font=f,fill=fill,anchor=anchor)
    txt(38,21,'CATACAUSTIC FOLIOS',21 if compact else 15)
    txt(962,21,'REFLECTED LIGHT' if compact else 'STUDIES IN REFLECTED LIGHT',19 if compact else 13,anchor='rt')
    sheet.paste(panel,(0,px(59)))
    y = 946
    txt(38,y+3,'PLATE '+r['plate'],20 if compact else 14)
    txt(960,y+3,'03 INKS' if compact else 'SINGLE REFLECTION   /   03 INKS',19 if compact else 13,anchor='rt')
    txt(33,981,r['title'],73,'serif',available=929)
    txt(39,1078,r['subtitle'],22 if compact else 19,'sans',available=923)
    draw.line((px(38),px(1122),px(962),px(1122)), fill='#918b7f',width=max(1,px(1)))
    # A side-on direction dial keeps the changing source legible at thumbnail size.
    cx,cy,rad = px(51),px(1140),max(3,px(11))
    theta = np.deg2rad(angle)
    tip = (cx+round(rad*np.cos(theta)),cy-round(rad*np.sin(theta)))
    draw.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),outline='#9c9688')
    draw.line(((cx,cy),tip),fill='#37312c',width=max(1,px(2)))
    tip_radius = max(1,px(2))
    draw.ellipse((tip[0]-tip_radius,tip[1]-tip_radius,tip[0]+tip_radius,tip[1]+tip_radius),fill='#37312c')
    txt(75,1133,f"{r['source']['kind'].upper()} SOURCE   /   {angle:+06.1f} DEG",17 if compact else 12)
    txt(962,1134,f"APERTURE   {r['mirror']['aperture'][0]:+g} TO {r['mirror']['aperture'][1]:+g} DEG",16 if compact else 12,anchor='rt')
    return sheet


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('recipe',type=Path)
    ap.add_argument('output',type=Path,help='PNG print or looping animated WebP')
    ap.add_argument('--width',type=int,help='240..2400 pixels; default 960 still, 480 motion')
    ap.add_argument('--frames',type=int,default=40,help='motion frames, 2..240')
    ap.add_argument('--fps',type=int,default=12,help='motion frames/sec, 1..40')
    ap.add_argument('--phase',type=float,default=0,help='cycle offset in turns')
    a = ap.parse_args()
    suffix = a.output.suffix.lower()
    width = a.width if a.width is not None else (480 if suffix=='.webp' else 960)
    if suffix not in ['.png','.webp'] or not 240<=width<=2400 or not 2<=a.frames<=240 or not 1<=a.fps<=40 or not math.isfinite(a.phase):
        ap.error('invalid output format, width, frame count, fps, or phase')
    if suffix=='.webp' and width**2 * a.frames > 32_000_000:
        ap.error('animation exceeds 32 million width-squared frames; reduce width or frames')
    tmp = None
    try:
        recipe = load_recipe(a.recipe)
        a.output.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=a.output.parent,suffix=suffix,delete=False) as f:
            tmp = Path(f.name)
        if suffix=='.png':
            compose(recipe,width,a.phase%1).save(tmp,optimize=True)
        else:
            frames = [compose(recipe,width,(a.phase+i/a.frames)%1) for i in range(a.frames)]
            frames[0].save(tmp,save_all=True,append_images=frames[1:],duration=round(1000/a.fps),loop=0,quality=85,method=4)
        os.replace(tmp,a.output)
    except (ValueError,OSError) as exc:
        ap.exit(2,f'folio: {exc}\n')
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


if __name__=='__main__':
    main()
