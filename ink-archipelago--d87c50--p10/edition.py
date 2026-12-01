#!/usr/bin/env python3
"""Generate a reproducible printed edition of an imaginary archipelago."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from engrave import PLATES, render_svg
from terrain import terrain, sampled_mass, initial_sites, relax

VERSION = 3


def bounded_int(lo, hi):
    def convert(s):
        value = int(s)
        if not lo <= value <= hi:
            raise argparse.ArgumentTypeError(f'use an integer in {lo}..{hi}')
        return value
    return convert


def tide_value(s):
    value = float(s)
    if not .28 <= value <= .62:
        raise argparse.ArgumentTypeError('use a tide in 0.28..0.62')
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plate',choices=PLATES,default='narrows')
    parser.add_argument('--seed',type=bounded_int(0,2**32-1),default=741)
    parser.add_argument('--sites',type=bounded_int(128,8500),default=4300)
    parser.add_argument('--passes',type=bounded_int(0,80),default=16)
    parser.add_argument('--tide',type=tide_value,default=.42,help='shoreline elevation (0.28–0.62)')
    parser.add_argument('--format-version',type=int,choices=(1,2,3),default=VERSION,help='render an earlier published plate revision')
    parser.add_argument('--out',required=True,type=Path,help='output directory for the named edition')
    parser.add_argument('--png',action='store_true',help='also rasterize the SVG with Inkscape at 1200 px wide')
    parser.add_argument('--dpi',type=bounded_int(72,600),help='with --png, render a physical-size proof at 72–600 dpi')
    args=parser.parse_args()
    if args.dpi and not args.png:
        parser.error('--dpi requires --png')
    if args.png and not shutil.which('inkscape'):
        parser.error('--png requires Inkscape on PATH')
    settings={k:getattr(args,k) for k in ('plate','seed','sites','passes','tide')}
    settings['format_version']=args.format_version
    x,y,z=terrain(args.seed,args.plate)
    samples,w,shadow=sampled_mass(x,y,z,args.tide)
    sites=initial_sites(samples,w,args.sites,args.seed)
    sites,history=relax(samples,w,sites,args.passes)
    svg=render_svg(args.seed,args.plate,sites,z,shadow,args.tide,settings)
    args.out.mkdir(parents=True,exist_ok=True)
    stem=f'{args.plate}-{args.seed}-{args.sites}m-{args.passes}p-t{args.tide}'
    if args.format_version != VERSION:
        stem += f'-v{args.format_version}'
    # Keep complete outputs together and replace files only after rendering succeeds.
    with tempfile.TemporaryDirectory(dir=args.out) as stage:
        base=Path(stage)
        svg_file=base/(stem+'.svg')
        svg_file.write_bytes(svg.encode('utf-8'))
        manifest=dict(recipe=settings,active_samples=len(w),total_mass=float(w.sum()),iterations=history,
                      svg_sha256=hashlib.sha256(svg.encode('utf-8')).hexdigest())
        if args.png:
            suffix=f'-{args.dpi}dpi.png' if args.dpi else '.png'
            png_file=base/(stem+suffix)
            resolution=f'--export-dpi={args.dpi}' if args.dpi else '--export-width=1200'
            subprocess.run(['inkscape',str(svg_file),'--export-type=png',resolution,
                            f'--export-filename={png_file}'],check=True,stdout=subprocess.DEVNULL)
        (base/(stem+'.json')).write_text(json.dumps(manifest,indent=2)+'\n')
        for path in sorted(base.iterdir()):
            print(path.replace(args.out/path.name))

if __name__=='__main__':
    main()
