"""Offline printer spool preview and byte-offset inspector. Python 3.10+."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import zlib
from collections import Counter

from ribbon import MAX_INPUT, UNIT, Paper, decode

DPI = 216
GUTTER = UNIT // 8
RADIUS = 13


def ink_level(count):
    """A visual convention for repeated hits, shared by both renderers."""
    return max(20, round(255 * .38 ** min(count, 8)))


def svg_page(dots, paper):
    w, h = paper.width, paper.height
    items = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w+.25}in" height="{h+.25}in" viewBox="{-GUTTER} {-GUTTER} {w*UNIT+2*GUTTER} {h*UNIT+2*GUTTER}">',
             '<title>Ribbon Carriage · printed sheet</title>',
             f'<rect x="{-GUTTER}" y="{-GUTTER}" width="100%" height="100%" fill="white"/>']
    for (x, y), count in sorted(dots.items(), key=lambda item: item[0][::-1]):
        color = f'{ink_level(count):02x}' * 3
        items.append(f'<circle cx="{x}" cy="{y}" r="{RADIUS}" fill="#{color}"/>')
    items.append('</svg>')
    return '\n'.join(items).encode('utf-8')


def chunk(tag, payload):
    return struct.pack('>I', len(payload)) + tag + payload + struct.pack('>I', zlib.crc32(tag+payload))


def png_page(dots, paper):
    w = round((paper.width+.25) * DPI)
    h = round((paper.height+.25) * DPI)
    pixels = bytearray(b'\xff' * (w*h))
    scale = DPI / UNIT
    radius = RADIUS * scale
    for (x,y), count in dots.items():
        cx, cy = (GUTTER+x)*scale, (GUTTER+y)*scale
        ink = ink_level(count)
        for j in range(int(cy-radius)-1, int(cy+radius)+2):
            for i in range(int(cx-radius)-1, int(cx+radius)+2):
                # One-pixel linear edge coverage; sample at pixel centres.
                coverage = max(0, min(1, radius+.5-math.hypot(i+.5-cx,j+.5-cy)))
                if coverage:
                    at = j*w+i
                    pixels[at] = min(pixels[at], round(255+(ink-255)*coverage))
    rows = b''.join(b'\x00'+pixels[y*w:(y+1)*w] for y in range(h))
    ppm = round(DPI/.0254)
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+
            chunk(b'pHYs',struct.pack('>IIB',ppm,ppm,1))+chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b''))


def export(job, out):
    out.mkdir()  # Reserve a fresh destination; existing print jobs remain intact.
    report = job.report()
    report['sheets'] = []
    for page in range(1, job.page_count+1):
        dots = job.marks.get(page, {})
        name = f'page-{page:03d}'
        (out/(name+'.svg')).write_bytes(svg_page(dots,job.paper))
        (out/(name+'.png')).write_bytes(png_page(dots,job.paper))
        hist = Counter(dots.values())
        report['sheets'].append(dict(page=page, dot_locations=len(dots), strikes=sum(dots.values()),
                                     by_hit_count=dict(sorted(hist.items()))))
    (out/'trace.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='Inspect a raw 9-pin ESC/P graphics spool')
    sub = parser.add_subparsers(dest='action',required=True)
    for action in ('render','inspect','strike'):
        command = sub.add_parser(action)
        command.add_argument('input', type=Path)
        command.add_argument('--paper', type=int, nargs=2, default=[8,11], metavar=('WIDTH','HEIGHT'),
                             help='printable paper area in whole inches (default 8 11)')
        if action == 'render':
            command.add_argument('output',type=Path, help='new directory')
        elif action == 'inspect':
            command.add_argument('offset',type=lambda v:int(v,0), help='zero-based offset (decimal or 0x...)')
        else:
            command.add_argument('page',type=int,help='sheet number, starting at 1')
            command.add_argument('x',type=int,help='x in 1/2160-inch ticks')
            command.add_argument('y',type=int,help='y in 1/2160-inch ticks')
    args = parser.parse_args()
    try:
        with args.input.open('rb') as stream:
            job = decode(stream.read(MAX_INPUT+1), Paper(*args.paper))
        if args.action == 'render':
            export(job,args.output)
            print(f'{job.page_count} sheet(s), {len(job.warnings)} warning(s) · {args.output}/trace.json')
        elif args.action == 'strike':
            hits = job.strikes(args.page, args.x, args.y)
            print(json.dumps(dict(page=args.page, x=args.x,y=args.y, count=len(hits), strikes=hits), indent=2))
        else:
            print(json.dumps(job.inspect(args.offset), ensure_ascii=False, indent=2))
        if job.error:
            print(json.dumps(job.error),file=sys.stderr)
            return 2
    except (ValueError,OSError) as exc:
        print(exc,file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
