"""Bake a quadratic outline to an SDF and reconstruct it from disk."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from shape import Shape
from sampling import viewport,sample,encode,coverage,save_coverage,write_asset,read_asset,bilinear
from reference import polygons,ref_coverage,boundary_probes


def size_arg(value):
    size = int(value)
    if not 4<=size<=1024:
        raise argparse.ArgumentTypeError("size must be 4..1024")
    return size


def bake(source,out,size,margin,band,rule,proof_sizes):
    if not math.isfinite(margin) or margin<0 or not math.isfinite(band) or band<=0:
        raise ValueError("margin must be finite and nonnegative; range must be finite and positive")
    doc = json.loads(source.read_text())
    shape = Shape(doc,rule)
    view = viewport(shape,margin)
    texture = encode(sample(shape,view,size),band)
    write_asset(out,shape,view,band,texture)
    texture,view,band = read_asset(out/'field.json')
    rings = polygons(doc)
    contour_pts = boundary_probes([rings[n] for n in shape.active],view[2]/500)
    residual = abs(bilinear(texture,view,band,contour_pts.real,contour_pts.imag))
    metrics = {'boundary_samples':len(residual),'boundary_abs_mean_world':float(residual.mean()),
               'boundary_abs_max_world':float(residual.max()),'coverage':[]}
    for scale in proof_sizes:
        result = coverage(texture,view,band,scale)
        reference = ref_coverage(rings,view,shape.rule,scale)
        delta = abs(result-reference)
        save_coverage(result,out/f'rebuilt-{scale}.png')
        save_coverage(reference,out/f'reference-{scale}.png')
        metrics['coverage'].append({'display_size':scale,'mean_abs_coverage':float(delta.mean()),
                                    'abs_error_area_pixels':float(delta.sum())})
    (out/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True,dest='cmd')
    p = sub.add_parser('bake',help='generate a linear grayscale field, metrics and size proofs')
    p.add_argument('path',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--size',type=size_arg,default=48)
    p.add_argument('--margin',type=float,default=7.,help='world units per side')
    p.add_argument('--range',type=float,default=6.,dest='band',help='representable half-range in world units')
    p.add_argument('--fill',choices=['nonzero','evenodd'])
    p.add_argument('--proof',type=size_arg,nargs='+',default=[18,48,144])
    p = sub.add_parser('render',help='read a generated asset and render its zero contour')
    p.add_argument('metadata',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--size',type=size_arg,default=144)
    a = parser.parse_args()
    try:
        if a.cmd=='bake':
            bake(a.path,a.out,a.size,a.margin,a.band,a.fill,a.proof)
        else:
            tex,view,band = read_asset(a.metadata)
            save_coverage(coverage(tex,view,band,a.size),a.output)
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2,f"contour: {exc}\n")


if __name__=='__main__':
    main()
