#!/usr/bin/env python3
"""Phosphor Cue: inspect a raw CD+G graphics track at its packet clock."""
import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
import csv
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import zlib

WIDTH, HEIGHT, RATE, PACKET = 300, 216, 300, 24
NAMES = {1: 'MemoryPreset', 2: 'BorderPreset', 6: 'TileBlock',
         20: 'ScrollPreset', 24: 'ScrollCopy', 28: 'DefineTransparentColor',
         30: 'LoadColorTableLow', 31: 'LoadColorTableHigh', 38: 'TileBlockXOR'}


class Graphics:
    def __init__(self, transparency='table', channel=(0, 1)):
        self.vram = bytearray(WIDTH * HEIGHT)
        self.colors = [(0, 0, 0)] * 16
        self.alpha = [255] * 16
        self.offset = (0, 0)
        self.border = 0
        self.transparency = transparency
        self.channel = channel

    def apply(self, packet):
        cmd, op = packet[0] & 63, packet[1] & 63
        if cmd != 9:
            return 'NonGraphics', 'idle', f'command={cmd}'
        d = [b & 63 for b in packet[4:20]]
        name = NAMES.get(op)
        if name is None:
            return 'Unknown', 'warning', f'instruction={op}'
        color = d[0] & 15
        if op == 1:
            repeat = d[1] & 15
            if repeat:
                return name, 'repeat', f'index={color} repeat={repeat}'
            self.vram[:] = bytes([color]) * len(self.vram)
            self.offset = (0, 0)
            details = f'index={color}'
        elif op == 2:
            self.border = color
            details = f'index={color}'
        elif op in (30, 31):
            start = 0 if op == 30 else 8
            for j in range(8):
                rgb = d[j*2] * 64 + d[j*2+1]
                self.colors[start+j] = tuple(((rgb >> bit) & 15) * 17 for bit in (8, 4, 0))
            details = ' '.join(f'{i}=#{bytes(self.colors[i]).hex()}' for i in range(start, start+8))
        elif op in (6, 38):
            row, col = d[2] & 31, d[3]
            channel = ((d[0] & 48) >> 2) | (d[1] >> 4)
            details = f'row={row} col={col} channel={channel} indices={color},{d[1] & 15}'
            if row >= 18 or col >= 50:
                return name, 'warning', details + ' outside VRAM'
            if self.channel is not None and channel not in self.channel:
                return name, 'filtered', details
            pair = (color, d[1] & 15)
            for y, bits in enumerate(d[4:]):
                i = (row * 12 + y) * WIDTH + col * 6
                for x in range(6):
                    index = pair[(bits >> (5-x)) & 1]
                    if op == 38:
                        index ^= self.vram[i+x]
                    self.vram[i+x] = index
        elif op in (20, 24):
            hx, vy = d[1] >> 4, d[2] >> 4
            ox, oy = d[1] & 7, d[2] & 15
            details = f'coarse={hx},{vy} offset={ox},{oy} fill={color}'
            if hx == 3 or vy == 3 or ox > 5 or oy > 11:
                return name, 'warning', details + ' reserved scroll value'
            dx, dy = (0, 6, -6)[hx], (0, 12, -12)[vy]
            if dx or dy:
                self.scroll(dx, dy, color, wrap=op == 24)
            self.offset = (ox, oy)
        elif self.transparency == 'index':
            self.alpha = [255] * 16
            self.alpha[color] = 0
            details = f'transparent_index={color}'
        else:
            self.alpha = [255 - round(v * 255 / 63) for v in d]
            details = 'alpha=' + ','.join(map(str, self.alpha))
        return name, 'ok', details

    def scroll(self, dx, dy, color, wrap):
        old = self.vram
        result = bytearray([color]) * len(old)
        for y in range(HEIGHT):
            sy = y - dy
            if not wrap and not 0 <= sy < HEIGHT:
                continue
            i = (sy % HEIGHT) * WIDTH
            row = old[i:i+WIDTH]
            if dx:
                if wrap:
                    row = row[-dx:] + row[:-dx]
                elif dx > 0:
                    row = bytes([color])*dx + row[:-dx]
                else:
                    row = row[-dx:] + bytes([color])*(-dx)
            result[y*WIDTH:(y+1)*WIDTH] = row
        self.vram = result

    def image(self, view):
        if view == 'memory':
            return WIDTH, HEIGHT, self.vram
        ox, oy = self.offset
        indices = bytearray()
        for y in range(12 + oy, 204 + oy):
            i = y * WIDTH + 6 + ox
            indices.extend(self.vram[i:i+288])
        if view == 'display':
            return 288, 192, indices
        tv = bytearray([self.border]) * (WIDTH * HEIGHT)
        for y in range(192):
            start = (12 + y) * WIDTH + 6
            tv[start:start+288] = indices[y*288:(y+1)*288]
        return WIDTH, HEIGHT, tv

    def pixel(self, view, x, y):
        width,height = (288,192) if view == 'display' else (WIDTH,HEIGHT)
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError(f'pixel outside {width}x{height} {view} view')
        coord = None
        if view == 'memory':
            coord = (x,y)
        elif view == 'display':
            coord = (x+6+self.offset[0],y+12+self.offset[1])
        elif 6 <= x < 294 and 12 <= y < 204:
            coord = (x+self.offset[0],y+self.offset[1])
        index = self.vram[coord[1]*WIDTH+coord[0]] if coord else self.border
        return dict(view=view, xy=[x,y], source='memory' if coord else 'border',
                    memory_xy=coord, offset=self.offset, index=index,
                    rgba=(*self.colors[index],self.alpha[index]))

    def png(self, view):
        w, h, data = self.image(view)
        def chunk(kind, payload):
            return (struct.pack('>I', len(payload)) + kind + payload
                    + struct.pack('>I', zlib.crc32(kind + payload)))
        rows = b''.join(b'\x00' + data[i:i+w] for i in range(0, w*h, w))
        header = struct.pack('>IIBBBBB', w,h,8,3,0,0,0)
        palette = bytes(c for rgb in self.colors for c in rgb)
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'PLTE', palette)
                + chunk(b'tRNS', bytes(self.alpha)) + chunk(b'IDAT', zlib.compress(rows, 9))
                + chunk(b'IEND', b''))


def seconds(value):
    pieces = value.split(':')
    if len(pieces) == 2:
        if not pieces[0].isdigit():
            raise ValueError('minutes must be nonnegative integers')
        minute = int(pieces[0])
    elif len(pieces) == 1:
        minute = 0
    else:
        raise ValueError('use seconds or MM:SS.s')
    try:
        sec = Fraction(pieces[-1])
    except (ValueError, ZeroDivisionError):
        raise ValueError('invalid second value') from None
    if sec < 0 or (len(pieces) == 2 and sec >= 60):
        raise ValueError('seconds outside range')
    return minute * 60 + sec


def packet_at(value, total):
    t = seconds(value)
    if t > Fraction(total, RATE):
        raise ValueError('time exceeds track duration')
    return min(int(t * RATE), total-1)


@contextmanager
def output_file(destination):
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as temporary:
        staging = Path(temporary.name)
        try:
            yield temporary
            temporary.close()
            os.replace(staging, destination)
        finally:
            staging.unlink(missing_ok=True)


def replay(track, state, last):
    with track.open('rb') as source:
        for number in range(last+1):
            packet = source.read(PACKET)
            if len(packet) != PACKET:
                raise ValueError(f'file shortened while reading packet {number}')
            yield number, packet, state.apply(packet)


def run(args):
    if args.action in ('frame','batch') and (args.output.resolve() == args.track.resolve()
            or (args.output.exists() and args.output.samefile(args.track))):
        raise ValueError('output and input refer to the same file')
    size = args.track.stat().st_size
    total, tail = divmod(size, PACKET)
    if size == 0 or tail:
        raise ValueError(f'invalid track length {size}: {total} full packets plus {tail} trailing bytes')
    state = Graphics(args.transparency, args.channel)
    scan = args.action == 'scan'
    batch = args.action == 'batch'
    last = total - 1
    if batch:
        requests = [dict(requested=v,packet=packet_at(v,total)) for v in args.at]
        targets = {r['packet'] for r in requests}
        last = max(targets)
        digest = sha256()
        try:
            from contact import ContactArchive
        except ImportError as exc:
            raise ValueError('batch requires Pillow >= 10.1: python3 -m pip install "Pillow>=10.1"') from exc
    elif not scan:
        if args.packet is not None:
            last = args.packet
        elif args.at is not None:
            last = packet_at(args.at,total)
        if not 0 <= last < total:
            raise ValueError(f'packet outside valid range 0..{total-1}')

    writer = None
    if scan and args.format == 'tsv':
        writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
        writer.writerow(('packet', 'seconds', 'byte', 'instruction', 'status', 'detail'))
    counts = Counter()
    first_warnings = []
    with ExitStack() as outputs:
        if batch:
            sink = outputs.enter_context(output_file(args.output))
            archive = outputs.enter_context(ContactArchive(sink))
        for number, packet, (name,status,detail) in replay(args.track,state,last):
            counts[status] += 1
            if status == 'warning' and len(first_warnings) < 5:
                first_warnings.append(f'#{number} {name} {detail}')
            if batch:
                digest.update(packet)
                if number in targets:
                    archive.add(number,state.png(args.view),counts['warning'])
            if scan and (status != 'idle' or args.all_packets):
                stamp = f'{number/RATE:.6f}'
                if writer:
                    writer.writerow((number, stamp, number*PACKET, name, status, detail))
                else:
                    print(json.dumps(dict(packet=number, seconds=stamp, byte=number*PACKET,
                                          instruction=name, status=status, detail=detail)))
        if batch:
            archive.finish(dict(schema_version=1, track=args.track.name, total_packets=total,
                                decoded_packets=last+1, decoded_prefix_sha256=digest.hexdigest(),
                                view=args.view, channels=args.channel, transparency=args.transparency,
                                requests=requests, status_counts=counts, first_warnings=first_warnings))
    if args.action == 'pixel':
        point = state.pixel(args.view, *args.xy)
        print(json.dumps(dict(packet=last, byte=last*PACKET, **point)))
    if args.action == 'frame':
        with output_file(args.output) as output:
            output.write(state.png(args.view))
    print(f'packets={total} duration={total/RATE:.6f}s last={last} '
          + ' '.join(f'{k}={v}' for k,v in sorted(counts.items())), file=sys.stderr)
    for warning in first_warnings:
        print(warning, file=sys.stderr)
    if counts['idle'] == last+1:
        print('No graphics packets in inspected range.', file=sys.stderr)
    return 1 if counts['warning'] else 0


def channels(value):
    if value == 'all':
        return None
    try:
        chosen = tuple(int(k) for k in value.split(','))
        if all(0 <= k < 16 for k in chosen):
            return chosen
    except ValueError:
        pass
    raise argparse.ArgumentTypeError('use channels 0..15 separated by commas, or all')


def main():
    p = argparse.ArgumentParser(description='磷光检片 · inspect raw CD+G tracks on the 300 Hz packet clock')
    actions = p.add_subparsers(dest='action', required=True)
    scan = actions.add_parser('scan', help='write command timeline to stdout')
    scan.add_argument('--format', choices=('tsv','jsonl'), default='tsv')
    scan.add_argument('--all-packets', action='store_true', help='include non-graphics packet slots')
    frame = actions.add_parser('frame', help='replay packets and export an indexed PNG')
    pixel = actions.add_parser('pixel', help='locate a displayed index in graphics memory')
    pixel.add_argument('--xy', type=int, nargs=2, required=True, metavar=('X','Y'))
    for sub in (pixel, frame):
        group = sub.add_mutually_exclusive_group()
        group.add_argument('--at', metavar='SECONDS|MM:SS', help='inclusive packet start time (default end)')
        group.add_argument('--packet', type=int, help='inclusive packet number, starting at zero')
        sub.add_argument('--view', choices=('display','tv','memory'), default='display')
    batch = actions.add_parser('batch', help='one-pass indexed frames and contact sheets in a ZIP')
    batch.add_argument('--at', nargs='+', action='extend', required=True, metavar='TIME')
    batch.add_argument('--view', choices=('display','tv','memory'), default='display')
    for sub in (batch, frame):
        sub.add_argument('-o','--output', type=Path, required=True)
    for sub in (scan, frame, pixel, batch):
        sub.add_argument('track', type=Path)
        sub.add_argument('--channel', type=channels, default=(0,1), help='tile channels, e.g. 0,2 or all (default 0,1)')
        sub.add_argument('--transparency', choices=('index','table'), default='table',
                         help='instruction 28 interpretation')
    try:
        return run(p.parse_args())
    except (ValueError, OSError) as e:
        print(f'phosphor: {e}', file=sys.stderr)
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
