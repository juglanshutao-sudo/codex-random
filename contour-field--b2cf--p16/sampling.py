"""Pixel-center sampling in a square, y-up world viewport."""
import json
import numpy as np
from PIL import Image
from geometry import row_crossings


def viewport(shape, margin):
    x0,y0,x1,y1 = shape.bounds
    span = max(x1-x0,y1-y0)+2*margin
    return [(x0+x1-span)/2,(y0+y1-span)/2,span]


def grid_axis(view, size, flip=False):
    x,y,span = view
    u = (np.arange(size)+.5)/size
    return y+span*(1-u) if flip else x+span*u


def sample(shape, view, size):
    xs = grid_axis(view,size)
    out = []
    for y in grid_axis(view,size,True):
        row = row_crossings(shape.edges,y)
        out.append([shape.signed(complex(x,y),row) for x in xs])
    return np.array(out)


def encode(distances, band):
    return np.floor(np.clip(.5+distances/(2*band),0,1)*255+.5).astype(np.uint8)


def bilinear(texture, view, band, x, y):
    x0,y0,span = view
    n = len(texture)
    fx = np.clip((x-x0)*n/span-.5,0,n-1)
    fy = np.clip((1-(y-y0)/span)*n-.5,0,n-1)
    i,j = np.floor(fx).astype(int),np.floor(fy).astype(int)
    ii,jj = np.minimum(i+1,n-1),np.minimum(j+1,n-1)
    wx,wy = fx-i,fy-j
    raw = ((1-wy)*((1-wx)*texture[j,i]+wx*texture[j,ii]) +
           wy*((1-wx)*texture[jj,i]+wx*texture[jj,ii]))
    return (raw/255-.5)*(2*band)


def coverage(texture,view,band,size,samples=4):
    xx = grid_axis(view,size*samples)
    yy = grid_axis(view,size*samples,True)
    blocks = []
    for j in range(0,len(yy),samples*20):
        mask = bilinear(texture,view,band,xx[None,:],yy[j:j+samples*20,None]) >= 0
        blocks.append(mask.reshape(-1,samples,size,samples).mean(axis=(1,3)))
    return np.vstack(blocks)


def save_coverage(fractions,path):
    Image.fromarray(np.rint(fractions*255).astype('uint8')).save(path)


def write_asset(out,shape,view,band,texture):
    out.mkdir(parents=True,exist_ok=True)
    Image.fromarray(texture).save(out/'field.png')
    n = len(texture)
    meta = dict(format='contour-field/1', texture='field.png', width=n, height=n,
                viewport=view, half_range=band, fill=shape.rule, active_contours=shape.active,
                signed_inside='positive', linear_data=True, row_order='top-down',
                viewport_order=['xmin','ymin','side'], texel_center='u=(col+0.5)/width, v=(row+0.5)/height; x=xmin+u*side, y=ymin+(1-v)*side',
                decode='d=(code/255-0.5)*2*half_range; use linear filtering, clamp to edge')
    (out/'field.json').write_text(json.dumps(meta,indent=2)+'\n')


def read_asset(meta_path):
    meta = json.loads(meta_path.read_text())
    if not isinstance(meta,dict) or meta.get('format')!='contour-field/1':
        raise ValueError("unsupported metadata version")
    for field, expected in [('row_order','top-down'), ('signed_inside','positive'), ('linear_data',True)]:
        value = meta.get(field)
        if type(value) is not type(expected) or value != expected:
            raise ValueError(f"unsupported {field}: expected {expected!r}, received {value!r}")
    n = meta.get('width')
    view,band = meta.get('viewport'),meta.get('half_range')
    if (type(n) is not int or n!=meta.get('height') or not 4<=n<=1024 or
            not isinstance(view,list) or len(view)!=3 or
            any(type(v) not in (float,int) or not np.isfinite(v) for v in view) or view[2]<=0 or
            type(band) not in (float,int) or not np.isfinite(band) or band<=0 or
            meta.get('texture')!='field.png'):
        raise ValueError("invalid field dimensions, viewport, range or texture name")
    with Image.open(meta_path.parent/'field.png') as image:
        if image.mode!='L' or image.size!=(n,n):
            raise ValueError("field.png must be an 8-bit grayscale image with the declared size")
        return np.asarray(image),view,band
