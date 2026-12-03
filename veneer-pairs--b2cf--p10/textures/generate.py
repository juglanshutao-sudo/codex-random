"""Generate the four original illustrative veneers, along long-grain x."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
ROOT=Path(__file__).resolve().parent
for i,(name,base) in enumerate([('walnut',[83,54,39]),('maple',[218,185,134]),('cherry',[179,107,66]),('ash',[176,151,109])]):
 rng=np.random.default_rng(404+i)
 h,w=360,720
 y,x=np.mgrid[0:h,0:w]
 coarse=gaussian_filter(rng.normal(size=(h,w)),(5,26),mode='wrap')
 phase=y+8*np.sin(x/w*2*np.pi+.01*y)+4*np.sin(x/w*4*np.pi-.013*y)+3.5*np.sin(.05*y+np.cos(x/w*2*np.pi))+coarse*21
 phase+=9*np.cos(x/w*2*np.pi)*np.sin(y/h*4*np.pi)
 slow=np.sin(phase/h*2*np.pi*18+np.sin(phase/h*2*np.pi*4)*1.9)
 pore=gaussian_filter(rng.normal(size=(h,w)),(.42,5),mode='wrap')
 ripple=np.sin(phase/h*2*np.pi*89+np.sin(phase/h*2*np.pi*7))*1.5
 grain=5*slow-12*np.maximum(0,slow-.56)**1.3+3*np.sin(phase/h*2*np.pi*42)+ripple+16*pore+rng.normal(0,1.7,(h,w))
 img=np.clip(np.array(base)[None,None,:]+grain[:,:,None]*np.array([1.15,.96,.73]),0,255).astype(np.uint8)
 Image.fromarray(img).save(ROOT/f'{name}.webp',quality=83,method=6)
