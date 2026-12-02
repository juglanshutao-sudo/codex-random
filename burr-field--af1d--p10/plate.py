"""A reproducible tooth field, registered stock and local burnishing operations."""
from math import radians, sin, cos
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def grid(width):
    height = round(width * 0.72)
    y, x = np.ogrid[:height, :width]
    return (x.astype("f") + .5) / width, (y.astype("f") + .5) / height

def cloud(rng, size, knots):
    w, h = size
    small = rng.integers(0, 256, (knots, round(knots*w/h)), dtype=np.uint8)
    pixels = Image.fromarray(small).resize(size, Image.Resampling.BICUBIC)
    return np.asarray(pixels, dtype="f") / 255

def rock(width, seed, angles):
    """Each rotated sweep deposits irregular, elongated tooth pits on copper."""
    x, y = grid(width)
    height = y.shape[0]
    rng = np.random.default_rng(np.random.SeedSequence([seed, 418]))
    density = np.zeros((height, width), dtype="f")
    for angle in angles:
        a = radians(angle)
        travel = (x*cos(a) + y*.72*sin(a))*width
        cross = (-x*sin(a) + y*.72*cos(a))*width
        phase1, phase2, pitch = rng.uniform(0, 4, 3)
        along = travel / (4.8 + pitch*.22) + phase1
        across = cross / (2.9 + pitch*.11) + phase2
        along += .34*np.sin(cross*.065) + .13*np.sin(cross*.18)
        across += .30*np.sin(travel*.032 + phase2)
        a_dist = (along+.5) % 1 - .5
        b_dist = (across+.5) % 1 - .5
        pits = np.exp(-(a_dist*a_dist*9 + b_dist*b_dist*36))
        density += .116 + pits * (.68 + .62*rng.random(density.shape, dtype="f"))
    burr = (1-np.exp(-density*.90)).astype("f")
    fibre = rng.normal(0, .82, burr.shape).astype("f")
    fibre += (cloud(rng, (width,height), 22)-.5)*3
    return burr, fibre

def burnish(burr, mask, pressure):
    return burr * (1 - pressure * np.clip(mask, 0, 1))

def impression(burr, fibre):
    """Ink transfer increases monotonically with retained tooth height."""
    ink = np.clip(burr*1.16, 0, 1)**.82
    stock = np.array([239., 229., 207.], dtype="f")
    lampblack = np.array([23., 29., 30.], dtype="f")
    rgb = stock + ink[..., None] * (lampblack-stock) + fibre[...,None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype("uint8"))

def path_mask(size, points, radius, feather):
    """Rasterize a rounded stroke in proof-space normalized coordinates."""
    w,h = size
    pts = [(round(px*w),round(py*h)) for px,py in points]
    r = max(1,round(radius*w))
    mask = Image.new("L", size)
    d = ImageDraw.Draw(mask)
    d.line(pts, fill=255, width=2*r, joint="curve")
    for px,py in pts:
        d.ellipse((px-r,py-r,px+r,py+r),fill=255)
    if feather:
        mask = mask.filter(ImageFilter.GaussianBlur(w*feather))
    return np.asarray(mask,dtype="f")/255
