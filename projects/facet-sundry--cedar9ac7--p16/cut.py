"""Breakwater, an original parameterized glass print. Run python cut.py --help."""
import argparse
import hashlib
import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

HERE = Path(__file__).resolve().parent
PALETTES = {
    'lagoon': ['#ede2ca','#e88655','#195452','#07505c','#196d73','#429694',
               '#67b7a5','#9bdac1','#c3efd3','#273d42'],
    'ember': ['#ece0cd','#dcaa60','#6a313a','#542e45','#963e48','#bb5a4c',
              '#d78761','#e4b68c','#ffdda2','#47313c']
}
KEYS = ('paper','sun','sea','deep','blue','teal','mist','pale','foam','ink')
GLASS = KEYS[3:9]
# The segments have different slopes, and meet at a continuous height.
RENDERER = '3.0'
PROFILES = {
    'classic': [(0.,0.),(.13,.22),(.49,.47),(1.,.57)],
    'single': [(0.,0.),(1.,.57)],
    'terrace': [(0.,0.),(.13,.22),(.30,.28),(.39,.28),
                (.56,.46),(.72,.51),(.82,.51),(1.,.57)]
}


def palette(name):
    return {key: np.array(list(bytes.fromhex(s[1:])), dtype=np.float32)
            for key, s in zip(KEYS, PALETTES[name])}


def load_scene(source):
    data = json.loads(source.decode('utf-8'))
    if not isinstance(data, dict) or data.get('format') != 1:
        raise ValueError('scene format must be 1')
    rows = data.get('pieces')
    if not isinstance(rows, list) or not 1 <= len(rows) <= 160:
        raise ValueError('scene needs 1 to 160 pieces')
    pieces = []
    for index, row in enumerate(rows, 1):
        try:
            if not isinstance(row, dict) or row['glass'] not in GLASS:
                raise ValueError('unknown glass color')
            v = np.array(row['vertices'], dtype=np.float64)
            if v.ndim != 2 or v.shape[1] != 2 or not 3 <= len(v) <= 32:
                raise ValueError('expected 3 to 32 coordinate pairs')
            if not np.isfinite(v).all() or (abs(v) > 4000).any():
                raise ValueError('coordinates must be finite and within ±4000')
            area = np.sum(v[:,0]*np.roll(v[:,1],-1) - np.roll(v[:,0],-1)*v[:,1])
            if area < 0:
                v = v[::-1]
            # The same outline can start at any vertex, including in material sampling.
            first = np.lexsort((v[:,1],v[:,0]))[0]
            v = np.roll(v,-first,axis=0)
            edges = np.roll(v,-1,axis=0) - v
            lengths = np.hypot(edges[:,0],edges[:,1])
            if (lengths <= .001).any():
                raise ValueError('zero-length edge')
            normals = np.stack((-edges[:,1],edges[:,0]), axis=-1) / lengths[:,None]
            for j, (a,n) in enumerate(zip(v,normals)):
                other = np.delete(v,[j,(j+1)%len(v)],axis=0)
                if ((other-a) @ n <= 1e-6).any():
                    raise ValueError('vertices must trace a strictly convex polygon')
            bevel = float(row['bevel'])
            if not .1 <= bevel <= 3:
                raise ValueError('piece bevel must lie in [0.1, 3]')
        except (KeyError, TypeError, ValueError, OverflowError) as e:
            raise ValueError(f'piece {index}: {e}') from e
        pieces.append((v.astype(np.float32),normals.astype(np.float32),row['glass'],bevel))
    return pieces


def mix(a, b, amount):
    return a + (b-a) * amount


def smooth(value):
    t = np.clip(value,0,1)
    return t*t*(3-2*t)


def backdrop(x,y,c):
    # A warm sky, a half-tone sun, low horizon and long lines of retreating water.
    tone = .06 + .13*np.clip(y/600,0,1) + .05*np.sin(x/455)
    sky = mix(c['paper'],np.array([251,209,159],np.float32),tone[...,None])
    radius = np.hypot(x-507,y-271)
    sun = smooth(147.0-radius)
    screen = (np.cos(y*1.33) + np.cos(x*1.33)) * .021
    sky = mix(sky,c['sun'],(sun*(.95+screen))[...,None])
    level = .13 + .66*np.clip((y-464)/310,0,1)
    water = mix(c['paper']*.87,c['sea'],level[...,None])
    bars = ((471,1.2),(478,2.2),(487,1.4),(506,3),(526,1.2),(555,2.4),
            (577,4),(598,2),(634,6),(671,3),(705,8),(759,4))
    for i,(h,w) in enumerate(bars):
        cut = smooth(1.7-abs(y-h)/w)*(.4 + .55*(.5+.5*np.cos(x/130+i))**3)
        water = mix(water,c['sea'],(cut*.46)[...,None])
    return mix(sky,water,smooth(y-463)[...,None])


def environment(nx,ny,slope,light,c):
    # Reflect the frontal view vector about the unit surface normal.
    length = np.sqrt(1+slope*slope)
    rx = -2*nx*slope/(length*length)
    ry = -2*ny*slope/(length*length)
    rz = (1-slope*slope)/(1+slope*slope)
    azimuth = rx*math.cos(light) + ry*math.sin(light)
    elevation = rx*(-math.sin(light)) + ry*math.cos(light)
    field = .47 + .41*azimuth + .14*elevation - .15*rz
    # Window, ocean and amber bounce bands in an original procedural environment.
    stops = [-.25,.12,.28,.46,.58,.74,.92,1.3]
    colors = [c['deep']*.40,c['deep']*.55,c['teal']*.76,c['foam'],c['paper']*1.04,
              c['blue'],c['sun'],c['paper']*1.04]
    return np.stack([np.interp(field,stops,[v[k] for v in colors])
                     for k in range(3)],axis=-1).astype(np.float32)


def cut_slope(t, width, scale, profile):
    # Integrating height over the pixel footprint softens subpixel step junctions.
    stops, heights = np.asarray(PROFILES[profile]).T
    footprint = 1.0 / (width*scale)
    upper = np.interp(t+footprint*.5, stops, heights)
    lower = np.interp(t-footprint*.5, stops, heights)
    return ((upper-lower)/footprint).astype(np.float32)


def pane(region,x,y,v,normals,pigment,width,light,c,scale,profile):
    d = np.full((y.size,x.size),np.inf,dtype=np.float32)
    nx,ny = np.zeros_like(d),np.zeros_like(d)
    for a,n in zip(v,normals):
        dist = (x-a[0])*n[0] + (y-a[1])*n[1]
        select = dist < d
        nx = np.where(select,n[0],nx)
        ny = np.where(select,n[1],ny)
        np.minimum(d,dist,out=d)
    slope = cut_slope(d/width,width,scale,profile)
    reflects = environment(nx,ny,slope,light,c)
    tx = x - nx*slope*width*.80
    ty = y - ny*slope*width*.80
    through = backdrop(tx,ty,c)
    # Tint transmitted scenery more strongly inside thicker, deeper pieces.
    center = np.clip(d/(width*5),0,1)
    variability = float(np.sin(v[0,0]*.13 + v[0,1]*.073))
    transmission = .29 + .115*(1-center) + .045*variability
    # Clearer crown glass carries the solar disk across multiple adjoining panes.
    clarity = {'deep': .04, 'blue': .09, 'teal': .15, 'mist': .30,
               'pale': .34, 'foam': .38}[pigment]
    crown = np.clip((465-ty)/140,0,1)
    transmission = np.clip(transmission + clarity*crown,0,.86)
    body = mix(c[pigment],through,transmission[...,None])
    strength = .075 + .75*np.minimum(slope,1)
    col = mix(body,reflects,strength[...,None])
    line = np.clip(1-abs(d-.65)/.68,0,1)
    col = mix(col,c['foam'],(line*(.35+.3*np.maximum(0,nx)))[...,None])
    alpha = np.clip(.5+d*scale,0,1)[...,None]
    region[:] = mix(region,col,alpha)


def image_for(pieces,width,cut,angle,colors,profile):
    scale = width/800
    sampling = 2 if width <= 1600 else 1
    picture_scale = scale*.96*sampling
    height = round(width*1.25)
    paper = tuple(colors['paper'].astype(int))
    out = Image.new('RGB',(width,height),paper)
    left,top = round(40*scale),round(48*scale)
    pw,ph = round(720*scale),round(768*scale)
    sw,sh = pw*sampling,ph*sampling
    art = Image.new('RGB',(sw,sh)) if sampling>1 else out
    xs = (np.arange(sw,dtype=np.float32)+.5)/picture_scale
    for start in range(0,sh,96):
        ys = (np.arange(start,min(start+96,sh),dtype=np.float32)+.5)/picture_scale
        x,y = xs[None,:],ys[:,None]
        rgb = backdrop(x,y,colors)
        for v,normals,pigment,mul in pieces:
            lo,hi = v.min(axis=0),v.max(axis=0)
            if hi[1]+1 < ys[0] or lo[1]-1 > ys[-1]:
                continue
            i,j = np.searchsorted(xs,[lo[0]-1.5,hi[0]+1.5])
            a,b = np.searchsorted(ys,[lo[1]-1.5,hi[1]+1.5])
            if i < j and a < b:
                pane(rgb[a:b,i:j],x[:,i:j],y[a:b],v,normals,pigment,
                     cut*mul,angle,colors,picture_scale,profile)
        tile = Image.fromarray(np.rint(np.clip(rgb,0,255)).astype(np.uint8))
        if sampling==1:
            out.paste(tile,(left,top+start))
        else:
            art.paste(tile,(0,start))
    if sampling>1:
        out.paste(art.resize((pw,ph),Image.Resampling.LANCZOS),(left,top))
    draw = ImageDraw.Draw(out)
    ink = tuple(colors['ink'].astype(int))
    def place(pos,label,size,*,anchor='la'):
        f = ImageFont.load_default(size=max(4,round(size*scale)))
        draw.text(tuple(round(n*scale) for n in pos),label,fill=ink,font=f,anchor=anchor)
    place((40,856),'BREAKWATER',63)
    place((759,873),'FACET SUNDRY',14,anchor='ra')
    place((759,898),'GLASS STUDIES  /  I',11,anchor='ra')
    draw.line((left,round(951*scale),width-left,round(951*scale)),fill=ink,width=max(1,round(scale)))
    place((40,958),'RELIEF IN COLOURED GLASS',10)
    place((759,958),f'{profile.upper()}     /     CUT  {cut:g}     /     LIGHT  {math.degrees(angle):g}°',10,anchor='ra')
    return out


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='destination .png file')
    parser.add_argument('--scene',type=Path,default=HERE/'breakwater.json',help='editable polygon JSON')
    parser.add_argument('--width',type=int,default=960,help='print width in pixels, 320 to 5000')
    parser.add_argument('--bevel',type=float,default=12,help='cut width in print-space units, 2 to 36')
    parser.add_argument('--light',type=float,default=35,help='environment rotation in degrees')
    parser.add_argument('--profile',choices=PROFILES,default='terrace',help='cross section from lip to table')
    parser.add_argument('--palette',choices=PALETTES,default='lagoon')
    opts = parser.parse_args()
    try:
        if (not 320<=opts.width<=5000 or not 2<=opts.bevel<=36 or not math.isfinite(opts.light)):
            raise ValueError('expected width 320..5000, bevel 2..36, and finite light angle')
        if opts.output.suffix.lower() != '.png':
            raise ValueError('output needs a .png extension')
        source = opts.scene.read_bytes()
        pieces = load_scene(source)
        image = image_for(pieces,opts.width,opts.bevel,math.radians(opts.light%360),palette(opts.palette),opts.profile)
        info = PngImagePlugin.PngInfo()
        recipe = dict(renderer_version=RENDERER,profile=opts.profile,scene_sha256=hashlib.sha256(source).hexdigest(),
                      width=opts.width,bevel=opts.bevel,light=opts.light%360,palette=opts.palette)
        info.add_text('Recipe',json.dumps(recipe,sort_keys=True))
        with tempfile.NamedTemporaryFile(dir=opts.output.parent,delete=False) as f:
            temp = f.name
        try:
            image.save(temp,format='PNG',pnginfo=info,dpi=(300,300))
            os.replace(temp,opts.output)
        finally:
            Path(temp).unlink(missing_ok=True)
        print(f'{opts.output} · {image.width} × {image.height} · 300 ppi')
    except (OSError, ValueError, TypeError) as e:
        parser.exit(2,f'cut: {e}\n')


if __name__ == '__main__':
    cli()
