"""Black ink = 1. All algorithms work in the same normalized coverage domain."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

METHODS = ('threshold', 'bayer', 'raster', 'serpentine')


def load_target(path, width=None):
    with Image.open(path) as original:
        im = ImageOps.exif_transpose(original)
        if im.mode not in ('1', 'L', 'LA', 'RGB', 'RGBA', 'P'):
            raise ValueError(f'unsupported mode {im.mode}; supply an 8-bit RGB or grayscale image')
        rgba = im.convert('RGBA')
        white = Image.new('RGBA', rgba.size, 'white')
        gray = Image.alpha_composite(white, rgba).convert('L')
        if width is not None:
            height = max(1, round(gray.height * width / gray.width))
            gray = gray.resize((width, height), Image.Resampling.LANCZOS)
        return 1 - np.asarray(gray, dtype=np.float64) / 255


def write_binary(path, ink):
    # The Pillow boolean array maps True to white in a one-bit PNG.
    Image.fromarray(~np.asarray(ink, dtype=bool)).save(Path(path), format='PNG')


def bayer8():
    rank = np.zeros((1, 1), dtype=int)
    for _ in range(3):
        a = 4 * rank
        rank = np.block([[a, a+2], [a+3, a+1]])
    return (rank + .5) / 64


def binarize(target, method, phase=(0, 0)):
    if method == 'threshold':
        return target >= .5
    if method == 'bayer':
        x = (np.arange(target.shape[1]) + phase[0]) % 8
        y = (np.arange(target.shape[0]) + phase[1]) % 8
        return target >= bayer8()[np.ix_(y, x)]
    if method not in ('raster', 'serpentine'):
        raise ValueError(f'unknown method {method}')
    height, width = target.shape
    # Padding is a sink. Edge shares leave the canvas without renormalization.
    work = np.zeros((height+1, width+2), dtype=np.float64)
    work[:height, 1:-1] = target
    out = np.empty((height, width), dtype=bool)
    for y in range(height):
        direction = -1 if method == 'serpentine' and y % 2 else 1
        indices = range(1, width+1) if direction == 1 else range(width, 0, -1)
        for x in indices:
            value = work[y, x]
            dot = value >= .5
            out[y, x-1] = dot
            share = (value - float(dot)) / 16
            work[y, x+direction] += share * 7
            work[y+1, x-direction] += share * 3
            work[y+1, x] += share * 5
            work[y+1, x+direction] += share
    return out


def box_mean(field, size):
    if size < 1 or size > min(field.shape):
        raise ValueError('window does not fit the image')
    integral = np.pad(field, ((1, 0), (1, 0))).cumsum(axis=0, dtype=float).cumsum(axis=1)
    sums = integral[size:, size:] - integral[:-size, size:] - integral[size:, :-size] + integral[:-size, :-size]
    return sums / size**2
