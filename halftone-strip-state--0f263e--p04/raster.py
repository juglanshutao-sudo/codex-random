"""Linear-light 8-bit input, binary dots, and a lossless row boundary."""
import base64
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


SCHEME = 'fs-serpentine-linear8-le-f64-v1'


def load_image(path):
    with Image.open(path) as im:
        if im.mode != 'L':
            raise ValueError('supply an 8-bit grayscale image (Pillow mode L)')
        return np.array(im)


def save_dots(path, dots):
    Image.fromarray(dots.astype('uint8') * 255).convert('1').save(path, format='PNG')


def scan(pixels, start, stop, incoming=None, *, origin=0):
    """Return dots for [start, stop), and the error entering row stop."""
    h, w = pixels.shape
    if not 0 <= start < stop <= h:
        raise ValueError(f'row interval must satisfy 0 <= start < stop <= {h}')
    row = [0.0] * (w + 2) if incoming is None else list(incoming)
    if len(row) != w + 2:
        raise ValueError('incorrect carry width')
    dots = np.empty((stop - start, w), dtype=np.uint8)
    for y in range(start, stop):
        direction = 1 if (origin + y) % 2 == 0 else -1
        indices = range(w) if direction == 1 else range(w - 1, -1, -1)
        following = [0.0] * (w + 2)
        for x in indices:
            center = x + 1
            value = int(pixels[y, x]) / 255.0 + row[center]
            dot = int(value >= 0.5)
            dots[y - start, x] = dot
            error = (value - dot) / 16.0
            row[center + direction] += error * 7
            following[center - direction] += error * 3
            following[center] += error * 5
            following[center + direction] += error
        # The sentinel columns collect taps that leave the image.
        following[0] = following[-1] = 0.0
        row = following
    return dots, row


def image_id(pixels):
    return hashlib.sha256(pixels.tobytes()).hexdigest()


def pack_state(pixels, at, row):
    return make_checkpoint(pixels.shape, image_id(pixels), at, row)


def make_checkpoint(shape, digest, at, row):
    raw = np.asarray(row[1:-1], dtype='<f8').tobytes()
    state = dict(algorithm=SCHEME, image_sha256=digest, shape=list(shape),
                 next_row=at, error_le_f64=base64.b64encode(raw).decode())
    state['checksum'] = checksum(state)
    return state


def checksum(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def unpack_state(pixels, record):
    return restore_checkpoint(pixels.shape, image_id(pixels), record)


def restore_checkpoint(shape, digest, record):
    if not isinstance(record, dict):
        raise ValueError('invalid checkpoint document')
    state = dict(record)
    if state.pop('checksum', None) != checksum(state):
        raise ValueError('checkpoint checksum mismatch')
    if (state.get('algorithm') != SCHEME or state.get('shape') != list(shape)
            or state.get('image_sha256') != digest):
        raise ValueError('checkpoint belongs to another input or algorithm')
    at = state.get('next_row')
    if type(at) != int or not 0 <= at <= shape[0]:
        raise ValueError('invalid checkpoint row')
    raw = base64.b64decode(state['error_le_f64'], validate=True)
    if len(raw) != 8 * shape[1]:
        raise ValueError('incorrect checkpoint width')
    row = np.frombuffer(raw, dtype='<f8')
    if not np.isfinite(row).all():
        raise ValueError('nonfinite checkpoint values')
    return at, [0.0, *row.tolist(), 0.0]


def boundaries(n, height, phase):
    if height <= 0 or not 0 <= phase < height:
        raise ValueError('require strip height > 0 and 0 <= phase < strip height')
    return list(range(phase or height, n, height))


def strips(pixels, height, phase, mode):
    if mode not in ('reset', 'carry'):
        raise ValueError('unknown strip mode')
    edges = [0, *boundaries(len(pixels), height, phase), len(pixels)]
    pieces, row = [], None
    for start, stop in zip(edges, edges[1:]):
        piece, row = scan(pixels, start, stop, row if mode == 'carry' else None)
        pieces.append(piece)
    return np.concatenate(pieces)


def read_state(path):
    return json.loads(Path(path).read_text())
