"""Print an original rhomb study and export its editable plate and tile ledger."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from films import write_films
from grid import area, make_patch
from plates import EDITIONS, HEIGHT, LEFT, TOP, WIDTH, color_index, detail_halo, render


def numbers(values, bound, label):
    if not all(math.isfinite(x) and abs(x) <= bound for x in values):
        raise ValueError(f'{label} must be finite and between {-bound:g} and {bound:g}')
    return tuple(values)


def prepare(args):
    design=EDITIONS[args.edition]
    phases=numbers(args.offsets or design.offsets, 1, 'offsets')
    if abs(sum(phases)-round(sum(phases))) > 1e-12:
        raise ValueError('the five offsets must sum to an integer for Penrose matching')
    center=design.center if args.center is None else complex(*numbers(args.center,10000,'center'))
    register=design.register if args.register is None else complex(*numbers(args.register,1,'register'))
    edge=design.edge if args.edge is None else args.edge
    if not 5 <= edge <= 80:
        raise ValueError('edge must be between 5 and 80 mm')
    palette=args.palette or args.edition
    detail_tiles,effective,shift=make_patch(phases,center,WIDTH,HEIGHT,edge,args.resolve,
                                            padding=detail_halo(edge,register))
    tiles=[t for t in detail_tiles if t.visible > 1e-10]
    measured=math.fsum(t.visible for t in tiles)
    if abs(measured-WIDTH*HEIGHT) > 1e-4:
        raise ValueError('crop coverage check failed')
    recipe=dict(format_version=1,edition=args.edition,palette=palette,offsets=phases,
                effective_offsets=effective,resolve=args.resolve,perturbation_scale=shift,
                center=[center.real,center.imag],edge_mm=edge,register_mm=[register.real,register.imag],
                page_mm=[210,297],window_xywh_mm=[LEFT,TOP,WIDTH,HEIGHT],
                tile_count=len(tiles),visible_area_mm2=measured)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        bundle=Path(temp)/'edition'
        bundle.mkdir()
        svg=render(args.edition,tiles,edge,center,register,palette,detail_tiles)
        (bundle/'plate.svg').write_bytes(svg)
        if args.films:
            write_films(bundle/'films',svg,args.edition,palette)
        (bundle/'recipe.json').write_text(json.dumps(recipe,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        with (bundle/'tiles.csv').open('w',newline='',encoding='utf-8') as f:
            ledger=csv.writer(f,lineterminator='\n')
            ledger.writerow(('tile','kind','family_a','line_a','family_b','line_b','base_5d',
                             'ground_hex','clipped','visible_mm2','corners_window_mm'))
            for t in tiles:
                tone=color_index(args.edition,t,center,edge)
                corners=' '.join(f'{z.real:.6f},{z.imag:.6f}' for z in t.corners)
                ledger.writerow((t.key,'thick' if t.thick else 'thin',t.i,t.n,t.j,t.m,
                              ' '.join(map(str,t.base)),EDITIONS[palette].colors[tone],
                              int(area(t.corners)-t.visible>1e-6),f'{t.visible:.9f}',corners))
        if os.path.lexists(args.output):
            raise ValueError(f'destination already exists: {args.output}')
        bundle.rename(args.output)
    return recipe


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('edition',choices=EDITIONS,help='motif and default crop')
    parser.add_argument('output',type=Path,help='new directory for plate.svg, recipe.json and tiles.csv')
    parser.add_argument('--offsets',type=float,nargs=5,metavar=('A','B','C','D','E'),
                        help='five signed grid phases in [-1,1] with integral sum')
    parser.add_argument('--resolve',action='store_true',help='resolve singular grids with recorded zero-sum perturbation')
    parser.add_argument('--center',type=float,nargs=2,metavar=('X','Y'),help='window center in rhomb-edge units, y down')
    parser.add_argument('--edge',type=float,metavar='MM',help='rhomb edge length, 5–80 mm')
    parser.add_argument('--palette',choices=EDITIONS,help='ink set independent of motif')
    parser.add_argument('--register',type=float,nargs=2,metavar=('DX','DY'),help='illustration pass shift in mm, each ±1')
    parser.add_argument('--films',action='store_true',
                        help='also write registered black positives for each named opaque spot ink')
    args=parser.parse_args()
    try:
        r=prepare(args)
    except (ValueError,OSError) as exc:
        parser.exit(2,f'fivefold: {exc}\n')
    print(f"{args.output}/plate.svg  ·  {r['tile_count']} rhombi  ·  {r['visible_area_mm2']:.2f} mm²")
    if r['perturbation_scale']:
        print('Resolved local multiple crossing. Actual phases recorded in recipe.json.')


if __name__=='__main__':
    main()
