"""Single-image Netpbm P2/P5 and signed JSON I/O; exclusive publication of outputs."""
import json
import os
from pathlib import Path
import re
import tempfile

from pyramid import matrix_shape

SPACE = b' \t\n\r\v\f'
SKIP = re.compile(rb'(?:[ \t\n\r\v\f]+|\#[^\r\n]*)*')
TOKEN = re.compile(rb'[^\s#]+')
DIGITS = re.compile(rb'[0-9]+')
COMMENT_END = re.compile(rb'[\r\n]')


def read_pgm(data):
    pos = 0
    def token():
        nonlocal pos
        pos = SKIP.match(data, pos).end()
        m = TOKEN.match(data, pos)
        if not m:
            raise ValueError('truncated PGM header or samples')
        pos = m.end()
        return m.group()

    def number():
        raw = token()
        if not DIGITS.fullmatch(raw):
            raise ValueError('expected an unsigned PGM integer')
        return int(raw)

    kind = token()
    if kind not in (b'P2', b'P5'):
        raise ValueError('expected P2 or P5 PGM')
    w, h, maxval = number(), number(), number()
    if min(w,h) < 1 or not 1 <= maxval <= 65535:
        raise ValueError('invalid PGM dimensions or maxval')
    count = h*w
    if kind == b'P2':
        if count > len(data) - pos:
            raise ValueError('truncated PGM samples')
        values = [number() for _ in range(count)]
        if SKIP.match(data,pos).end() != len(data):
            raise ValueError('extra PGM samples')
    else:
        if data[pos:pos+1] == b'#':
            # The terminator of a comment attached to maxval is the raster separator.
            terminator = COMMENT_END.search(data,pos)
            if terminator is None:
                raise ValueError('unterminated comment after P5 maxval')
            pos = terminator.start()
        if pos == len(data) or data[pos] not in SPACE:
            raise ValueError('missing P5 header separator')
        size = 1 if maxval < 256 else 2
        # Accept CRLF headers without consuming a first raster byte that happens to be LF.
        offset = pos + 1
        if data[pos:pos+2] == b'\r\n' and len(data)-offset == count*size+1:
            offset += 1
        raster = data[offset:]
        if len(raster) != count*size:
            raise ValueError('P5 raster length disagrees with image shape')
        if size == 1:
            values = list(raster)
        else:
            values = [(a<<8)+b for a,b in zip(raster[::2],raster[1::2])]
    if max(values) > maxval:
        raise ValueError('PGM sample exceeds declared maxval')
    return [values[i:i+w] for i in range(0,count,w)], maxval


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def read_image(path):
    if Path(path).suffix.lower() == '.pgm':
        return read_pgm(Path(path).read_bytes())
    if Path(path).suffix.lower() != '.json':
        raise ValueError('input image must end in .pgm or .json')
    pixels = read_json(path)
    matrix_shape(pixels)
    return pixels, None


def publish(path, data):
    dest = Path(path)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
        name = f.name
    try:
        Path(name).write_bytes(data)
        os.link(name, dest)
    finally:
        os.unlink(name)


def write_json(path, value):
    publish(path, (json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n').encode())


def write_image(path, pixels, maxval):
    suffix = Path(path).suffix.lower()
    if suffix == '.json':
        write_json(path, pixels)
        return
    if suffix != '.pgm':
        raise ValueError('output image must end in .json or .pgm')
    h,w = matrix_shape(pixels)
    smallest = min(map(min,pixels))
    largest = max(map(max,pixels))
    if maxval is None:
        maxval = max(1, largest)
    if smallest < 0 or largest > maxval or maxval > 65535:
        raise ValueError('samples outside PGM range; use a signed .json output')
    header = f'P5\n{w} {h}\n{maxval}\n'.encode()
    if maxval < 256:
        raster = b''.join(bytes(row) for row in pixels)
    else:
        raster = b''.join(v.to_bytes(2,'big') for row in pixels for v in row)
    publish(path, header + raster)
