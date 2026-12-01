#!/usr/bin/env python3
"""Command-line interface to Chord Voxel."""
import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from geometry import Grid, Ray, integral, midpoint, trace
from study import run_benchmark
from quadrature import audit_bins, variation_bound


def trace_file(path, n, show_bins=False):
    spec = json.loads(Path(path).read_text(encoding='utf8'),parse_float=Decimal)
    if not isinstance(spec,dict) or not isinstance(spec.get('grid'),dict) or not isinstance(spec.get('rays'),list):
        raise ValueError('expected an object with grid and rays')
    data = spec['grid']
    grid = Grid(data['shape'],data['origin'],data['spacing'],data['density'])
    results = []
    for index,entry in enumerate(spec['rays']):
        if not isinstance(entry,dict):
            raise ValueError(f'ray {index} must contain start and end vectors')
        ray = Ray(entry['start'],entry['end'])
        chords = trace(grid,ray)
        results.append(dict(id=entry.get('id',index),integral=integral(grid,ray,chords),
                            length=ray.length(sum(c.stop-c.start for c in chords)),
                            midpoint=midpoint(grid,ray,n),samples_used=n if chords else 0,
                            chords=[dict(cell=c.cell,t=[str(c.start),str(c.stop)],
                                         length=ray.length(c.stop-c.start),
                                         contribution=ray.length((c.stop-c.start)*grid.value(c.cell)))
                                    for c in chords]))
        if show_bins:
            results[-1]["bins"] = audit_bins(grid, ray, chords, n)
            results[-1]["error_bound"] = variation_bound(grid, ray, chords, n)
    return dict(rays=results)


def main():
    parser = argparse.ArgumentParser(description='Integrate scalar density along finite 3-D line segments.')
    sub = parser.add_subparsers(dest='action',required=True)
    tr = sub.add_parser('trace',help='trace all rays of a JSON input scene')
    tr.add_argument('scene')
    tr.add_argument('--samples',type=int,default=16,help='midpoint sample count for every intersecting ray')
    tr.add_argument('--bins', action='store_true', help='show exact per-bin weights and signed midpoint errors')
    bench = sub.add_parser('bench',help='write paired per-ray CSV and JSON metrics')
    bench.add_argument('--out',type=Path,required=True)
    args = parser.parse_args()
    try:
        if args.action == 'trace':
            if args.samples < 1:
                raise ValueError('--samples must be positive')
            result = trace_file(args.scene, args.samples, args.bins)
        else:
            result = run_benchmark(args.out)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,OverflowError,OSError) as err:
        parser.exit(2,f'chord: {err}\n')


if __name__ == '__main__':
    main()
