"""Rasterise the editable art with the system SVG loader; grain is locked to the film gate."""
import numpy as np
import gi
gi.require_version('GdkPixbuf','2.0')
from gi.repository import GdkPixbuf
from PIL import Image
from artwork import svg


def grain():
    rng=np.random.default_rng(6684)
    yy,xx=np.mgrid[-1:1:450j,-1:1:800j]
    return (rng.normal(0,1.3,(450,800))-3.8*(xx*xx+yy*yy)**2).astype(np.int16)[:,:,None]


SCREEN=grain()


def frame(body):
    loader=GdkPixbuf.PixbufLoader.new_with_type('svg')
    loader.write(svg(body).encode())
    loader.close()
    p=loader.get_pixbuf()
    raw=np.frombuffer(p.get_pixels(),dtype=np.uint8).reshape(p.get_height(),p.get_rowstride())
    rgb=raw[:,:p.get_width()*p.get_n_channels()].reshape(450,800,-1)[:,:,:3]
    return Image.fromarray(np.clip(rgb.astype(np.int16)+SCREEN,0,255).astype(np.uint8))
