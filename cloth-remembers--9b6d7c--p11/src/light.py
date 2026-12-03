"""Signed analytic cross-section sampled on the same centreline as the cutting files."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

DIRECTIONS = {'west':(-1,0),'north':(0,-1),'east':(1,0),'south':(0,1),'proof':(-.76,-.65)}


def heightfield(strokes,size,ppm):
    w,h = np.rint(np.array(size)*ppm).astype(int)
    z = np.zeros((h,w),np.float32)
    for s in strokes:
        path = s.points*ppm
        r = s.width*ppm/2
        lo = np.maximum(0,np.floor(path.min(axis=0)-r-5).astype(int))
        hi = np.minimum([w,h],np.ceil(path.max(axis=0)+r+6).astype(int))
        seed = Image.new('L',tuple((hi-lo).tolist()))
        ImageDraw.Draw(seed).line([tuple(p) for p in (path-lo)],fill=255,width=1)
        dist = distance_transform_edt(np.array(seed)==0)
        profile = .5+.5*np.cos(np.pi*np.minimum(dist/r,1))
        z[lo[1]:hi[1],lo[0]:hi[0]] += (s.sign*min(.62,s.width*.26)*profile).astype('f')
    return gaussian_filter(z,.55)


def paper_surface(shape,seed):
    rng = np.random.default_rng(seed)
    h,w=shape
    # Fine fibre and aperiodic cloudy sizing, identical in all four observations.
    high = rng.standard_normal(shape,dtype=np.float32)
    filaments = gaussian_filter(high,(.65,2.5))
    coarse = rng.integers(70,180,(max(4,h//75),max(4,w//75)),dtype=np.uint8)
    sizing = np.asarray(Image.fromarray(coarse).resize((w,h),Image.Resampling.BICUBIC)).astype('f')
    return high*.96 + filaments*2.6 + (sizing-125)*.031


def render(z,texture,ppm,light):
    dy,dx = np.gradient(z,1/ppm)
    lx,ly = DIRECTIONS[light]
    norm = np.sqrt(1+dx*dx+dy*dy)
    # Low lamp plus diffuse room fill; the signed normal controls relief polarity.
    elevation = np.deg2rad(18)
    diffuse = (np.sin(elevation) - (dx*lx+dy*ly)*np.cos(elevation))/norm
    response = (diffuse-np.sin(elevation))*89
    response = np.where(response>0,30*np.tanh(response/30),response)
    surface = response+texture
    rgb = np.stack([surface+231,surface+226,surface+212],axis=2)
    return Image.fromarray(np.clip(np.rint(rgb),0,255).astype('uint8'))
