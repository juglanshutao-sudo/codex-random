"""Independent CAD I/O, wcs and sector oracle. Optional: ezdxf 1.4.5, mpmath 1.3.0."""
import csv
import io
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile

import ezdxf
import mpmath as mp
from ezdxf.math import Vec3

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import arcbook

def cli(*args):
    return subprocess.run([sys.executable,'-B',str(HERE/'arcbook.py'),*map(str,args)],
                          check=True,capture_output=True).stdout

def dist(a,b):
    return math.dist(a,b)

def drawing_check():
    sample = HERE/'examples/workshop.dxf'
    doc = ezdxf.readfile(sample)
    audit = doc.audit()
    assert not audit.fixes and not audit.errors
    native = list(doc.modelspace().query('LWPOLYLINE'))
    rows = list(csv.DictReader(io.StringIO(cli(sample,'--format','csv').decode())))
    assert len(rows) == 11 and set(row['handle'] for row in rows) == {e.dxf.handle for e in native}
    print(f'ezdxf={ezdxf.__version__} sample reopened: {len(native)} entities, {len(audit.fixes)} audit fixes, {len(audit.errors)} errors; {len(rows)} CSV rows')

def randomized_cad_check():
    seed = 837281
    rng = random.Random(seed)
    doc = ezdxf.new('R2010')
    doc.units = 4
    model = doc.modelspace()
    reference = {}
    # Known sectors supply analytical signed areas independently of bulge quadrature.
    for i in range(160):
        center = [rng.uniform(-500,500),rng.uniform(-500,500)]
        r = rng.uniform(0.25,120)
        angular_start = rng.uniform(-math.pi,math.pi)
        magnitude = rng.uniform(4,356)
        sweep = math.radians(magnitude if i%2 else -magnitude)
        angles = (angular_start,angular_start+sweep)
        points = [(center[0]+r*math.cos(a),center[1]+r*math.sin(a)) for a in angles]
        elevation = rng.uniform(-40,40)
        if i<5:
            normal = [(0,0,1),(0,0,-1),(.01,-.011,1),(.016,-.011,1),(1,0,0)][i]
        else:
            normal = [rng.uniform(-1,1) for _ in range(3)]
        p = model.add_lwpolyline([(*points[0],math.tan(sweep/4)),(*points[1],0),(*center,0)],
                                  format='xyb',close=True,dxfattribs={'extrusion':Vec3(normal).normalize(),'elevation':elevation})
        reference[p.dxf.handle] = (r,sweep,center)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'sectors.dxf'
        doc.saveas(path)
        native = ezdxf.readfile(path)
        audit = native.audit()
        assert not audit.errors and not audit.fixes
        measured = json.loads(cli(path))['entities']
    peaks = dict(length_relative=0., signed_area_relative=0., sweep_absolute=0.,
                 center_ocs_absolute=0., wcs_absolute=0., native_radius_relative=0.)
    assert len(measured) == len(reference)
    for actual in measured:
        handle = actual['handle']
        source = native.entitydb[handle]
        radius,sweep,center = reference[handle]
        curve = actual['segments'][0]
        native_arc = list(source.virtual_entities())[0]
        assert native_arc.dxftype() == 'ARC'
        to_world = source.ocs().to_wcs
        world_ref = [to_world((*p,source.dxf.elevation)) for p in [*list(source.vertices())[:2],center]]
        world_ref.append(native_arc.ocs().to_wcs(native_arc.dxf.center))
        candidates = [curve['start_wcs'],curve['end_wcs'],curve['center_wcs'],curve['center_wcs']]
        expected_area = radius**2*sweep/2
        expected_length = radius*(abs(sweep)+2)
        metrics = dict(length_relative=abs(actual['length']/expected_length-1),
                       signed_area_relative=abs(actual['signed_area']/expected_area-1),
                       sweep_absolute=abs(curve['sweep_radians']-sweep),
                       center_ocs_absolute=dist(curve['center_ocs'],center),
                       wcs_absolute=max(dist(p,q) for p,q in zip(world_ref,candidates)),
                       native_radius_relative=abs(curve['radius']/native_arc.dxf.radius-1))
        for key,value in metrics.items():
            peaks[key] = max(peaks[key],value)
    print(f'Seed {seed}: 160 original CAD sectors, 480 edge rows, random planes and OCS arbitrary-axis pole cases.')
    for key,value in peaks.items():
        print(f'  worst {key} = {value:.4g}')
        assert value < (2e-10 if key.endswith('absolute') else 2e-12)

def tiny_arc_check():
    mp.mp.dps = 210
    peak = 0.
    for sign in (-1,1):
        for small in [1e-60,1e-30,1e-12,1e-6,.01,.039999,.04,.040001,.41,1,2.41,1e20,1e60]:
            bulge = sign*small
            theta = 4*mp.atan(mp.mpf(bulge))
            r = (abs(mp.mpf(bulge))+1/abs(mp.mpf(bulge)))/4
            exact = r*r*(theta-mp.sin(theta))/2
            actual = arcbook.arc_area(1.,bulge,float(r),float(theta))
            peak = max(peak,float(abs(actual-exact)/abs(exact)))
    print(f'mpmath {mp.__version__}: 26 signed bulges, 210-digit oracle; worst relative segment-area error = {peak:.4g}')
    assert peak < 4e-13

if __name__ == '__main__':
    drawing_check()
    randomized_cad_check()
    tiny_arc_check()
