#!/usr/bin/env python3
"""Inspect a PCX raster and trace pixels to zero-based offsets in its original file."""
import argparse
from bisect import bisect_right
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

MAX_FILE = 64 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024
MAX_PIXELS = 24 * 1024 * 1024


class PCXError(ValueError):
    def __init__(self, message, offset):
        super().__init__(f'{message} (file offset {offset})')
        self.offset = offset


@dataclass(frozen=True)
class Run:
    offset: int
    stop: int
    start: int
    count: int
    value: int

    def evidence(self, data):
        return {'file_span': [self.offset, self.stop],
                'encoded_hex': data[self.offset:self.stop].hex(),
                'row_byte_span': [self.start, self.start + self.count],
                'count': self.count, 'value': self.value}


class PCX:
    def __init__(self, data):
        self.data = data
        if len(data) > MAX_FILE:
            raise PCXError('input exceeds file byte limit', 0)
        if len(data) < 128:
            raise PCXError('incomplete 128-byte header', len(data))
        if data[0] != 10:
            raise PCXError('expected ZSoft manufacturer 0x0a', 0)
        self.version, self.encoding, self.bits = data[1:4]
        if self.version not in (2, 5):
            raise PCXError('supported PCX versions are 2 and 5', 1)
        if self.encoding not in (0, 1):
            raise PCXError('unknown encoding', 2)
        xmin, ymin, xmax, ymax = struct.unpack_from('<4H', data, 4)
        self.origin = (xmin, ymin)
        self.width, self.height = xmax - xmin + 1, ymax - ymin + 1
        if self.width < 1 or self.height < 1:
            raise PCXError('inverted image bounds', 4)
        self.planes = data[65]
        self.stride = struct.unpack_from('<H', data, 66)[0]
        supported = (self.bits == 1 and self.planes in (1, 2, 3, 4)
                     or self.version == 5 and self.bits == 8 and self.planes in (1, 3))
        if not supported:
            raise PCXError('unsupported bit-depth / plane layout', 3)
        self.visible = (self.width * self.bits + 7) // 8
        self.row_size = self.planes * self.stride
        if self.stride < self.visible:
            raise PCXError('plane stride shorter than visible pixels', 66)
        if self.row_size * self.height > MAX_EXPANDED or self.width * self.height > MAX_PIXELS:
            raise PCXError('raster exceeds expanded-byte or pixel limit', 4)

        self.palette_start = None
        self.data_end = len(data)
        if self.bits == 8 and self.planes == 1:
            if len(data) < 128 + 769 or data[-769] != 12:
                raise PCXError('missing complete trailing VGA palette with 0x0c marker', len(data))
            self.palette_source = 'vga-trailer'
            self.palette_start = len(data) - 768
            self.data_end = self.palette_start - 1
        elif self.bits == 1 and self.planes == 1:
            self.palette_source = 'monochrome-0-black-1-white'
        elif self.bits == 1:
            self.palette_source = 'header-rgb'
            self.palette_start = 16
        else:
            self.palette_source = 'direct-rgb'

        self.row_offsets = [128]
        for y in range(self.height):
            end = self.row_offsets[-1]
            for run in self._runs(y):
                end = run.stop
            self.row_offsets.append(end)
        if self.row_offsets[-1] != self.data_end:
            raise PCXError('unaccounted bytes after final scanline', self.row_offsets[-1])

    @classmethod
    def open(cls, path):
        with Path(path).open('rb') as source:
            return cls(source.read(MAX_FILE + 1))

    def _runs(self, y):
        pos = self.row_offsets[y]
        written = 0
        while written < self.row_size:
            if pos >= self.data_end:
                raise PCXError(f'truncated row {y} at expanded byte {written}', pos)
            start = pos
            value = self.data[pos]
            count = 1
            pos += 1
            if self.encoding == 1 and value >= 192:
                count = value & 63
                if not count:
                    raise PCXError(f'zero-length run in row {y}', start)
                if pos >= self.data_end:
                    raise PCXError(f'missing run value in row {y}', pos)
                value = self.data[pos]
                pos += 1
            if written + count > self.row_size:
                raise PCXError(f'run exceeds row {y} by {written + count - self.row_size} bytes', start)
            yield Run(start, pos, written, count, value)
            written += count

    def summary(self):
        return {'sha256': sha256(self.data).hexdigest(), 'size_bytes': len(self.data),
                'dimensions': [self.width, self.height], 'origin': self.origin, 'version': self.version,
                'encoding': ['raw', 'rle'][self.encoding], 'bits_per_plane': self.bits, 'planes': self.planes,
                'bytes_per_line_per_plane': self.stride, 'whole_padding_bytes_per_plane': self.stride - self.visible,
                'unused_low_bits_last_visible_byte': self.visible * 8 - self.width * self.bits,
                'odd_stride': bool(self.stride % 2), 'raster_span': [128, self.data_end],
                'palette_source': self.palette_source, 'palette_start': self.palette_start}

    def palette(self):
        result = {'source': self.palette_source, 'entries': []}
        if self.palette_source == 'monochrome-0-black-1-white':
            result['entries'] = [{'index': i, 'rgb': [255*i] * 3, 'file_span': None, 'usable_index': True}
                                 for i in range(2)]
        elif self.palette_start is not None:
            count = 256 if self.bits == 8 else 16
            for i in range(count):
                start = self.palette_start + 3*i
                result['entries'].append({'index': i, 'rgb': list(self.data[start:start + 3]),
                                          'file_span': [start, start + 3], 'usable_index': i < 2 ** (self.bits * self.planes)})
        return result

    def _color(self, values):
        if self.palette_source == 'monochrome-0-black-1-white':
            return values[0], None, [values[0] * 255] * 3
        if self.palette_start is None:
            return None, None, list(values)
        index = values[0] if self.bits == 8 else sum(value << p for p, value in enumerate(values))
        start = self.palette_start + 3 * index
        return index, [start, start + 3], list(self.data[start:start + 3])

    def pixel(self, x, y):
        if not 0 <= x < self.width or not 0 <= y < self.height:
            raise ValueError(f'pixel ({x}, {y}) outside {self.width} x {self.height}')
        byte, bit_in_byte = divmod(x * self.bits, 8)
        shift = 8 - self.bits - bit_in_byte
        targets = [p * self.stride + byte for p in range(self.planes)]
        evidence = []
        values = []
        runs = iter(self._runs(y))
        run = next(runs)
        for p, target in enumerate(targets):
            while run.start + run.count <= target:
                run = next(runs)
            component = (run.value >> shift) & ((1 << self.bits) - 1)
            values.append(component)
            evidence.append(dict(plane=p, row_byte=target, bit_shift=shift, bit_count=self.bits,
                                 sample=component, run=run.evidence(self.data)))
        index, palette_span, rgb = self._color(values)
        return {'xy': [x, y], 'file_xy': [self.origin[0] + x, self.origin[1] + y],
                'scanline_span': self.row_offsets[y:y + 2], 'planes': evidence, 'index': index,
                'palette_source': self.palette_source, 'palette_rgb_span': palette_span, 'rgb': rgb}

    def locate(self, offset):
        if not 0 <= offset < len(self.data):
            raise ValueError(f'byte offset {offset} outside file')
        result = {'offset': offset, 'value': self.data[offset]}
        if self.palette_start is not None:
            entries = 256 if self.bits == 8 else 16
            if self.palette_start <= offset < self.palette_start + entries * 3:
                index, channel = divmod(offset - self.palette_start, 3)
                return dict(result, region=self.palette_source, palette_index=index,
                            channel='RGB'[channel], usable_index=index < 2 ** (self.bits * self.planes))
        if offset < 128:
            return dict(result, region='header')
        if offset == self.data_end:
            return dict(result, region='vga-palette-marker')

        y = bisect_right(self.row_offsets, offset) - 1
        run = next(run for run in self._runs(y) if run.offset <= offset < run.stop)
        if run.stop == run.offset + 1:
            role = 'literal'
        else:
            role = 'run-count' if offset == run.offset else 'run-value'
        segments = []
        pixels_per_byte = 8 // self.bits
        for plane in range(self.planes):
            base = plane * self.stride
            lo = max(run.start - base, 0)
            hi = min(run.start + run.count - base, self.stride)
            if lo >= hi:
                continue
            visible_end = min(hi, self.visible)
            if lo < visible_end:
                segments.append({'plane': plane, 'kind': 'visible',
                                 'plane_byte_span': [lo, visible_end],
                                 'x_span': [lo * pixels_per_byte, min(self.width, visible_end * pixels_per_byte)]})
                unused = self.visible * 8 - self.width * self.bits
                if visible_end == self.visible and unused:
                    segments.append({'plane': plane, 'kind': 'unused-low-bits',
                                     'plane_byte': self.visible - 1, 'lsb_mask': (1 << unused) - 1})
            if hi > self.visible:
                segments.append({'plane': plane, 'kind': 'padding-bytes',
                                 'plane_byte_span': [max(lo, self.visible), hi]})
        return dict(result, region='raster', role=role, y=y, run=run.evidence(self.data), segments=segments)

    def rgb_rows(self):
        for y in range(self.height):
            row = bytearray()
            for run in self._runs(y):
                row.extend(bytes((run.value,)) * run.count)
            if self.palette_source == 'monochrome-0-black-1-white':
                yield b''.join(b'\xff\xff\xff' if row[x // 8] & (128 >> (x % 8)) else b'\0\0\0'
                               for x in range(self.width))
                continue
            if self.palette_start is None:
                result = bytearray(self.width * 3)
                for p in range(3):
                    result[p::3] = row[p * self.stride:p * self.stride + self.width]
                yield result
                continue
            result = bytearray()
            for x in range(self.width):
                if self.bits == 8:
                    index = row[x]
                else:
                    byte, bit = divmod(x, 8)
                    index = sum(((row[p * self.stride + byte] >> (7 - bit)) & 1) << p for p in range(self.planes))
                offset = self.palette_start + 3 * index
                result.extend(self.data[offset:offset + 3])
            yield result

    def export_ppm(self, target):
        # Replace only after a successful full stream, including an fsync.
        tmpname = None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
                tmpname = tmp.name
                tmp.write(f'P6\n{self.width} {self.height}\n255\n'.encode('ascii'))
                for row in self.rgb_rows():
                    tmp.write(row)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmpname, target)
        finally:
            if tmpname and os.path.exists(tmpname):
                os.unlink(tmpname)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('info', 'pixel', 'palette', 'locate', 'export'):
        sub = commands.add_parser(command)
        sub.add_argument('file', type=Path)
        if command == 'pixel':
            sub.add_argument('x', type=int)
            sub.add_argument('y', type=int)
        if command == 'locate':
            sub.add_argument('offset', type=lambda s: int(s, 0), help='decimal or 0x-prefixed file offset')
        if command == 'export':
            sub.add_argument('ppm', type=Path)
    args = parser.parse_args()
    try:
        pcx = PCX.open(args.file)
        if args.command == 'export':
            if args.ppm.resolve() == args.file.resolve():
                raise ValueError('choose an output path different from the PCX input')
            pcx.export_ppm(args.ppm)
            return 0
        if args.command == 'info':
            result = pcx.summary()
        elif args.command == 'palette':
            result = pcx.palette()
        elif args.command == 'locate':
            result = pcx.locate(args.offset)
        else:
            result = pcx.pixel(args.x, args.y)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError) as error:
        print(f'pcxproof: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
