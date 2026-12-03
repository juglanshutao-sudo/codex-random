"""Reproduce the registered size × band experiment and raw probes."""
import csv
import json
import random
from pathlib import Path
import numpy as np
from PIL import Image
from shape import Shape
from reference import polygons,line_arrays,polygon_dist,windings,ref_coverage,boundary_probes
from sampling import viewport,sample,encode,bilinear,coverage,save_coverage,grid_axis


def table(path,rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def run():
    doc = json.loads(Path('examples/keel.json').read_text())
    shape = Shape(doc)
    view = viewport(shape,7)
    rings = polygons(doc)
    starts,ends = line_arrays(rings)
    rng = random.Random(20261202)
    bound = max(abs(e.a) for e in shape.edges)/(4*256**2)
    rows = []
    for _ in range(160):
        x,y = view[0]+rng.random()*view[2],view[1]+rng.random()*view[2]
        exact = shape.signed(complex(x,y))
        radius = polygon_dist(complex(x,y),starts,ends)
        sign = 1 if windings(starts,ends,y,x)%2 else -1
        rows.append(dict(x=x,y=y,curve_distance=exact,polyline_distance=sign*radius,
                         absolute_error=abs(exact-sign*radius)))
    output = Path('evidence')
    table(output/'distance-probes.csv',rows)
    error = max(r['absolute_error'] for r in rows)
    assert error <= bound+1e-8
    results = []
    reference = ref_coverage(rings,view,shape.rule,144)
    save_coverage(reference,Path('demo/reference-144.png'))
    # The square [71.5,76.5] x [13.5,18.5] encloses the 3.8-unit pinhole.
    # It lies inside the surrounding stroke except for that hole.
    # Horizontal scan at y=96 is tangent only at (53,96). Find the top
    # occupied sample anywhere near the tip, at a documented world-grid pitch.
    patch_x = np.arange(45,59.001,.05)
    patch_y = np.arange(65,96.001,.05)
    probes = boundary_probes(rings,view[2]/500)
    for size in [12,24,48,96]:
        # A bilinear patch reaches its minimum at a cell corner. Include
        # clipped corners of every texel-cell intersecting the probe window.
        xaxis,yaxis = grid_axis(view,size),grid_axis(view,size,True)
        hole_x = np.r_[71.5, xaxis[(xaxis>71.5)&(xaxis<76.5)],76.5]
        hole_y = np.r_[13.5, yaxis[(yaxis>13.5)&(yaxis<18.5)],18.5]
        field = sample(shape,view,size)
        for band in [2,6,16]:
            tex = encode(field,band)
            decoded = float(bilinear(tex,view,band,74.,16.))
            hole_min = float(bilinear(tex,view,band,hole_x[None,:],hole_y[:,None]).min())
            tip_patch = bilinear(tex,view,band,patch_x[None,:],patch_y[:,None])>=0
            top = patch_y[tip_patch.any(axis=1)].max(initial=65)
            cov = coverage(tex,view,band,144)
            delta = np.abs(reference-cov)
            boundary = abs(bilinear(tex,view,band,probes.real,probes.imag))
            results.append(dict(texture_size=size,half_range=band,
                pinhole_center_decode=decoded,pinhole_center_open=bool(decoded<0),
                pinhole_window_min=hole_min,window_has_exterior=bool(hole_min<0),
                tip_retreat_world=round(96-top,3),boundary_residual_mean=float(boundary.mean()),
                boundary_residual_max=float(boundary.max()),display_size=144,
                coverage_mean_abs=float(delta.mean()),coverage_error_area=float(delta.sum())))
            if band==6 and size in (12,24,48,96):
                save_coverage(cov,Path(f'demo/from-{size}.png'))
                Image.fromarray(tex).save(f'demo/field-{size}.png')
    table(output/'parameter-sweep.csv',results)
    summary = dict(seed=20261202,probe_count=len(rows),subdivisions_per_quadratic=256,
                   distance_error_bound=bound,observed_max_distance_error=error,
                   pinhole_center_truth=shape.signed(74+16j),tip_scan_pitch_world=.05,
                   truth_tip=[53,96],texture_sizes=[12,24,48,96],half_ranges=[2,6,16],
                   coverage_super_samples=dict(rebuilt=4, reference=8))
    (output/'experiment.json').write_text(json.dumps(summary,indent=2)+'\n')
    assert {r['pinhole_center_open'] for r in results}=={False,True}
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    run()
