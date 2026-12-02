"""Supplemental viewing-scale sensitivity probe for a periodic, opaque display."""
import numpy as np

from fixtures import PALETTES
from mosaic import reconstruct, decode, lab


def blur_periodic(image, sigma):
    if sigma==0:
        return image
    radius = int(np.ceil(4*sigma))
    shifts = np.arange(-radius,radius+1)
    weights = np.exp(-.5*(shifts/sigma)**2)
    weights /= weights.sum()
    for axis in [0,1]:
        image = sum(w*np.roll(image,int(dx),axis=axis) for w,dx in zip(weights,shifts))
    return image


def scale_rows():
    y, x = np.mgrid[:32,:32]
    rows = []
    for fixture,low,high,card in [
        ("neutral",[0,0,0],[255,255,255],"gray8"),
        ("chromatic",[239,63,71],[28,188,171],"studio12"),
    ]:
        for cell in [1,2,4]:
            checker = (x//cell+y//cell)%2==0
            source = np.where(checker[:,:,None],low,high)/255
            rendered = {d:decode(reconstruct(source,8,d,d,PALETTES[card]/255)) for d in ["linear","code"]}
            for sigma in [0,.25,.35,.5,.7,1,1.5,2,3,4]:
                target = lab(blur_periodic(decode(source),sigma))
                for method, result in rendered.items():
                    residual = lab(blur_periodic(result,sigma)) - target
                    score = np.sqrt(np.sum(residual**2,axis=-1).mean())
                    rows.append(dict(fixture=fixture,cell=cell,palette=card,block=8,sigma=sigma,
                                     method=method,de76_rms=float(score)))
    return rows
