"""Reversible integer raster archives with independently decodable tiles."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import struct
import sys
from tempfile import NamedTemporaryFile
import zlib

HEADER = struct.Struct('<4sIIHB')
ENTRY = struct.Struct('<QI')
U32 = struct.Struct('<I')
PATCH = struct.Struct('<HH')
PRED_HEADER = struct.Struct('<BBH')
METHODS = ('tilepatch', 'nopatch', 'raw', 'zlib', 'predzlib')
PACK_METHODS = METHODS + ("adaptive",)
# Tags: 0 raw; 1..3 bit-packed; 4 unfiltered zlib; 5..7 predicted zlib.
MAGIC = b'TP01'


def words(values):
    return struct.pack(f'<{len(values)}H', *values)


def prediction(values, i, width, kind):
    left = values[i-1] if i % width else 0
    above = values[i-width] if i >= width else 0
    if i < width:
        return left
    if i % width == 0:
        return above
    if kind == 1:
        return left
    if kind == 2:
        return above
    return left + above - values[i-width-1]


def residuals(values, width, kind):
    out = []
    for i, value in enumerate(values):
        d = (value - prediction(values, i, width, kind) + 32768) % 65536 - 32768
        out.append((d << 1) ^ (d >> 15))
    return out


def choose_width(values, patches):
    counts = [0] * 17
    for v in values:
        counts[v.bit_length()] += 1
    top = max(i for i, n in enumerate(counts) if n)
    n = len(values)
    if not patches:
        return (4 + (n * top + 7)//8, top)
    best = (4 + (n * top + 7)//8, top)
    exceptions = 0
    for b in range(top - 1, -1, -1):
        exceptions += counts[b+1]
        best = min(best, (4 + (n*b + 7)//8 + PATCH.size*exceptions, b))
    return best


def pack_residuals(values, kind, width):
    low = bytearray()
    patches = bytearray()
    buf = bits = 0
    mask = (1 << width) - 1
    for i, v in enumerate(values):
        buf |= (v & mask) << bits
        bits += width
        while bits >= 8:
            low.append(buf & 255)
            buf >>= 8
            bits -= 8
        if v >> width:
            patches += PATCH.pack(i, v >> width)
    if bits:
        low.append(buf)
    return PRED_HEADER.pack(kind, width, len(patches)//4) + low + patches


def pack_tile(values, width, method):
    if method == "adaptive":
        # Existing payload tags keep old decoders compatible. Only the
        # encoder spends extra work on comparing alternative payloads.
        candidates = (pack_tile(values, width, candidate)
                      for candidate in ("tilepatch", "zlib", "predzlib"))
        return min(candidates, key=len)
    raw = words(values)
    if method == 'raw':
        return b'\x00' + raw
    if method == 'zlib':
        return b'\x04' + zlib.compress(raw, 6)
    if method == 'predzlib':
        candidates = [bytes([kind+4]) + zlib.compress(words(residuals(values, width, kind)), 6)
                      for kind in (1, 2, 3)]
        return min(candidates, key=len)
    if method not in ('nopatch', 'tilepatch'):
        raise ValueError('unknown method')
    shortest = len(raw)+1
    selected = None
    for kind in (1, 2, 3):
        zz = residuals(values, width, kind)
        cost, b = choose_width(zz, method == 'tilepatch')
        if cost < shortest:
            shortest = cost
            selected = (zz, kind, b)
    return pack_residuals(*selected) if selected else b'\x00' + raw


def inflate(blob, n):
    dec = zlib.decompressobj()
    try:
        out = dec.decompress(blob, n + 1)
    except zlib.error as e:
        raise ValueError('invalid zlib stream') from e
    if len(out) != n or not dec.eof or dec.unused_data or dec.unconsumed_tail:
        raise ValueError('unexpected zlib stream length')
    return out


def unpack_tile(payload, w, h):
    n = w*h
    if not payload:
        raise ValueError('empty tile')
    kind = payload[0]
    if kind in (0, 4, 5, 6, 7):
        raw = payload[1:] if kind == 0 else inflate(payload[1:], 2*n)
        if len(raw) != 2*n:
            raise ValueError('invalid word count')
        values = list(struct.unpack(f'<{n}H', raw))
        if kind in (0, 4):
            return values
        kind -= 4
    elif kind in (1, 2, 3):
        if len(payload) < 4:
            raise ValueError('truncated tile header')
        _, b, e = PRED_HEADER.unpack_from(payload)
        stop = 4 + (n*b + 7)//8
        if b > 16 or e > n or len(payload) != stop + 4*e:
            raise ValueError('incorrect residual payload size')
        values = []
        buf = bits = 0
        pos = 4
        for _ in range(n):
            while bits < b:
                buf |= payload[pos] << bits
                bits += 8
                pos += 1
            values.append(buf & ((1 << b)-1))
            buf >>= b
            bits -= b
        if buf:
            raise ValueError('nonzero bit padding')
        previous = -1
        for i, high in PATCH.iter_unpack(payload[stop:]):
            if not previous < i < n or not 0 < (high << b) <= 65535:
                raise ValueError('invalid exception')
            values[i] |= high << b
            previous = i
    else:
        raise ValueError('unknown tile type')
    for i, r in enumerate(values):
        values[i] = (prediction(values, i, w, kind) + ((r >> 1) ^ -(r & 1))) & 65535
    return values


def encode(rows, tile=32, signed=False, method='tilepatch'):
    if not rows or not rows[0] or not 1 <= tile <= 128 or method not in PACK_METHODS:
        raise ValueError('nonempty raster, known method and tile size 1..128 required')
    height, width = len(rows), len(rows[0])
    low, high = (-32768, 32767) if signed else (0, 65535)
    for row in rows:
        if len(row) != width or any(type(v) is not int or not low <= v <= high for v in row):
            raise ValueError('ragged grid or value outside declared 16-bit type')
    header = HEADER.pack(MAGIC, width, height, tile, int(signed))
    index = bytearray()
    body = bytearray()
    for y in range(0, height, tile):
        for x in range(0, width, tile):
            values = [v & 65535 for row in rows[y:y+tile] for v in row[x:x+tile]]
            chunk = pack_tile(values, min(tile, width-x), method)
            index += ENTRY.pack(len(body), zlib.crc32(chunk))
            body += chunk
    meta = header + index
    return meta + U32.pack(zlib.crc32(meta)) + body


class Archive:
    """Caller owns a seekable binary file. Counters track per-handle logical reads."""
    def __init__(self, stream):
        self.stream = stream
        self.tiles_read = self.bytes_read = 0
        stream.seek(0, 2)
        size = stream.tell()
        stream.seek(0)
        header = self._take(HEADER.size)
        magic, self.w, self.h, self.tile, signed = HEADER.unpack(header)
        if magic != MAGIC or not self.w or not self.h or not 1 <= self.tile <= 128 or signed > 1:
            raise ValueError('invalid archive header')
        self.signed = bool(signed)
        self.nx = (self.w+self.tile-1)//self.tile
        count = self.nx*((self.h+self.tile-1)//self.tile)
        self.start = HEADER.size + count*ENTRY.size + U32.size
        if self.start + count > size:
            raise ValueError('file too short for declared dimensions')
        directory = self._take(count*ENTRY.size)
        if U32.unpack(self._take(4))[0] != zlib.crc32(header+directory):
            raise ValueError('directory checksum mismatch')
        self.entries = list(ENTRY.iter_unpack(directory))
        self.ends = [offset for offset, _ in self.entries[1:]] + [size-self.start]
        if self.entries[0][0] or any(start >= end for (start, _), end in zip(self.entries,self.ends)):
            raise ValueError('invalid tile offsets')

    def _take(self, n):
        data = self.stream.read(n)
        self.bytes_read += len(data)
        if len(data) != n:
            raise ValueError('short read')
        return data

    def read(self, x0=0, y0=0, x1=None, y1=None):
        x1 = self.w if x1 is None else x1
        y1 = self.h if y1 is None else y1
        if not (0 <= x0 < x1 <= self.w and 0 <= y0 < y1 <= self.h):
            raise ValueError('window must be a nonempty half-open rectangle within the raster')
        rows = [[0]*(x1-x0) for _ in range(y1-y0)]
        s = self.tile
        for ty in range(y0//s, (y1-1)//s+1):
            for tx in range(x0//s, (x1-1)//s+1):
                i = ty*self.nx + tx
                offset, crc = self.entries[i]
                self.stream.seek(self.start+offset)
                chunk = self._take(self.ends[i]-offset)
                if zlib.crc32(chunk) != crc:
                    raise ValueError(f'tile {i} checksum mismatch')
                self.tiles_read += 1
                x, y = tx*s, ty*s
                width = min(s,self.w-x)
                values = unpack_tile(chunk, width, min(s,self.h-y))
                a, b = max(x,x0), min(x+width,x1)
                for yy in range(max(y,y0), min(y+s,y1)):
                    first = (yy-y)*width + a-x
                    part = values[first:first+b-a]
                    if self.signed:
                        part = [v if v < 32768 else v-65536 for v in part]
                    rows[yy-y0][a-x0:b-x0] = part
        return rows


def publish(path, data):
    path = Path(path)
    with NamedTemporaryFile(dir=path.parent, prefix='.'+path.name+'.', delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    enc = sub.add_parser('pack', help='pack integer CSV, no header')
    enc.add_argument('input')
    enc.add_argument('output')
    enc.add_argument('--tile',type=int,default=32)
    enc.add_argument('--signed',action='store_true')
    enc.add_argument('--method', choices=PACK_METHODS, default='tilepatch')
    dec = sub.add_parser('read',help='extract a window to CSV')
    dec.add_argument('input')
    dec.add_argument('output')
    dec.add_argument('--window',nargs=4,type=int,metavar=('X0','Y0','X1','Y1'))
    inspect = sub.add_parser('info',help='inspect shape, index size and signedness')
    inspect.add_argument('input')
    args = parser.parse_args()
    try:
        if args.command == 'pack':
            with open(args.input, newline='') as f:
                rows = [[int(v) for v in row] for row in csv.reader(f)]
            data = encode(rows,args.tile,args.signed,args.method)
            publish(args.output,data)
            print(json.dumps({'archive_bytes':len(data),'shape':[len(rows),len(rows[0])]}))
        else:
            with open(args.input,'rb',buffering=0) as f:
                a = Archive(f)
                if args.command == 'read':
                    rows = a.read(*(args.window or []))
                    out = io.StringIO(newline='')
                    csv.writer(out,lineterminator='\n').writerows(rows)
                    publish(args.output,out.getvalue().encode())
                print(json.dumps({'width':a.w,'height':a.h,'signed':a.signed,
                                  'tile':a.tile,'tiles_read':a.tiles_read,
                                  'bytes_read':a.bytes_read,'metadata_bytes':a.start}))
    except (ValueError,OSError,OverflowError,csv.Error) as e:
        parser.exit(2,f'tilepatch: {e}\n')

if __name__ == '__main__':
    main()
