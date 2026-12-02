#!/usr/bin/env python3
"""Inspect and edit integer 5/3 subbands without losing sample precision."""
import argparse
import json
import sys

from imageio53 import read_image, read_json, write_image, write_json
from pyramid import AXIS_ORDERS, BANDS, analyze, band_values, box, residual, synthesize, validate


def parse_band(value):
    parts = value.split(':')
    if len(parts) != 2:
        raise ValueError('expected LEVEL:BAND, e.g. 1:HL')
    return int(parts[0]), parts[1].upper()


def detail_box(p, level, band):
    y0,y1,x0,x1 = box(p,level,band)
    if band == 'LL' or y0 == y1 or x0 == x1:
        raise ValueError('edits require a nonempty detail band')
    return y0,y1,x0,x1


def edit(p, drops, settings):
    if not (drops or settings):
        raise ValueError('provide --drop or --set')
    for target in drops:
        y0,y1,x0,x1 = detail_box(p,*parse_band(target))
        for row in p['packed'][y0:y1]:
            row[x0:x1] = [0]*(x1-x0)
    for edit_value in settings:
        parts = edit_value.split(':')
        if len(parts) != 5:
            raise ValueError('expected LEVEL:BAND:ROW:COL:VALUE')
        y0,y1,x0,x1 = detail_box(p, int(parts[0]), parts[1].upper())
        y,x,value = map(int,parts[2:])
        if not 0 <= y < y1-y0 or not 0 <= x < x1-x0:
            raise ValueError('coefficient coordinate outside selected band')
        p['packed'][y0+y][x0+x] = value


def inventory(p):
    levels = []
    for i in range(1,len(p['levels'])+1):
        bands = {}
        for band in BANDS:
            y0,y1,x0,x1 = box(p,i,band)
            values = [v for row in band_values(p,i,band) for v in row]
            bands[band] = {'shape':[y1-y0,x1-x0], 'min':min(values, default=None),
                           'max':max(values, default=None), 'energy':sum(v*v for v in values)}
        levels.append({'level':i, 'bands':bands})
    return {'shape':[len(p['packed']),len(p['packed'][0])],
            'axis_order':p.get('axis_order','rows-first'), 'levels':levels}


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    enc = subs.add_parser('encode', help='decompose a .json or .pgm image')
    enc.add_argument('input')
    enc.add_argument('output')
    enc.add_argument('--levels',type=int,help='default: continue until a single approximation remains')
    enc.add_argument('--axis-order', choices=AXIS_ORDERS, default='rows-first',
                     help='analysis pass order; columns-first matches OpenJPEG at origin (0, 0)')
    dec = subs.add_parser('decode', help='restore full image or an intermediate approximation')
    dec.add_argument('input')
    dec.add_argument('output')
    dec.add_argument('--scale',type=int,default=0,help='0 = full size; 1 = first low-pass image')
    info = subs.add_parser('inspect', help='print per-level band shapes, ranges and squared coefficient sums')
    info.add_argument('input')
    band = subs.add_parser('band', help='save one LL, HL, LH or HH band as a JSON matrix')
    band.add_argument('input')
    band.add_argument('level_band',metavar='LEVEL:BAND')
    band.add_argument('output')
    ed = subs.add_parser('edit', help='write a new pyramid after zeroing or setting detail coefficients')
    ed.add_argument('input')
    ed.add_argument('output')
    ed.add_argument('--drop',action='append',default=[],metavar='LEVEL:BAND')
    ed.add_argument('--set',action='append',default=[],metavar='LEVEL:BAND:ROW:COL:VALUE')
    diff = subs.add_parser('diff',help='write signed residuals and exact error statistics')
    diff.add_argument('source')
    diff.add_argument('rebuilt')
    diff.add_argument('output')
    args = parser.parse_args()

    if args.command == 'diff':
        result = residual(read_image(args.source)[0], read_image(args.rebuilt)[0])
        write_json(args.output, result)
        print(json.dumps({k:v for k,v in result.items() if k!='residual'}))
    elif args.command == 'encode':
        pixels, maxval = read_image(args.input)
        p = analyze(pixels,args.levels,maxval,args.axis_order)
        write_json(args.output,p)
        print(f"encoded {len(pixels[0])} x {len(pixels)}, {len(p['levels'])} levels")
    else:
        p = read_json(args.input)
        validate(p)
        if args.command == 'decode':
            pixels = synthesize(p,args.scale)
            write_image(args.output,pixels,p.get('pgm_maxval'))
            print(f'restored {len(pixels[0])} x {len(pixels)}, scale {args.scale}')
        elif args.command == 'inspect':
            print(json.dumps(inventory(p),indent=2))
        elif args.command == 'band':
            level, name = parse_band(args.level_band)
            y0,y1,x0,x1 = box(p,level,name)
            write_json(args.output,band_values(p,level,name))
            print(f'{name} level {level}, {x1-x0} x {y1-y0}')
        elif args.command == 'edit':
            edit(p,args.drop,args.set)
            write_json(args.output,p)
            print(f'edited {args.output}')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(cli())
    except FileExistsError as exc:
        sys.exit(f'error: output already exists: {exc.filename2 or exc.filename}')
    except (ValueError, OSError, RecursionError) as exc:
        sys.exit(f'error: {exc}')
