"""Reproduce both preregistered hypotheses and save every generated input."""
import argparse
import json
import math
import platform
import random
import subprocess
from pathlib import Path

import numpy as np
import scipy
from scipy.spatial import ConvexHull, HalfspaceIntersection

ROOT = Path(__file__).resolve().parent

def run(action, data, *args):
    proc = subprocess.run(['node', ROOT/'cli.mjs', action, '-', *args],
                          input=json.dumps(data), text=True, capture_output=True, check=True)
    return json.loads(proc.stdout)

def save(directory, name, value):
    (directory/name).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')

def reference(rows):
    radians = np.deg2rad([row['angle'] for row in rows])
    normals = np.column_stack([np.cos(radians), np.sin(radians)])
    energy = np.array([row['energy'] for row in rows])
    vertices = HalfspaceIntersection(np.column_stack([normals, -energy]), np.zeros(2)).intersections
    hull = ConvexHull(vertices)
    poly = vertices[hull.vertices]
    lengths = np.zeros(len(rows))
    for start, end in zip(poly, np.roll(poly, -1, axis=0)):
        mid = (start+end)/2
        lengths[np.argmin(np.abs(normals@mid - energy))] += np.linalg.norm(end-start)
    return {'area':hull.volume, 'vertices':poly.tolist(), 'lengths':lengths.tolist()}

def experiment(out):
    out.mkdir(parents=True, exist_ok=True)
    square = json.loads((ROOT/'examples/square.json').read_text())
    trace = run('sweep', square)
    truth = [1/math.sqrt(2), math.sqrt(2)]
    assert len(trace['brackets']) == 2, trace['brackets']
    errors = [abs((br['low']+br['high'])/2 - t) for br,t in zip(trace['brackets'],truth)]
    factors = sorted(set([p['x'] for p in trace['points']] + [t+d for t in truth for d in [-1e-5,0,1e-5]]))
    def varying(delta):
        return [dict(r,energy=(r['energy']*delta if r['family']=='Diagonal' else r['energy'])) for r in square]
    values = run('batch',[varying(v) for v in factors])
    cases = []
    for factor,actual in zip(factors,values):
        count = len(actual['active'])
        expected = 8 if truth[0] < factor < truth[1] else 4
        cases.append({'factor':factor,'expected_count':expected,'observed_count':count,'area':actual['area']})
    save(out,'analytic.json', {'points':cases,'boundaries':trace['brackets'],'truth':truth,'errors':errors})
    rng = random.Random(710221)
    inputs = []
    for _ in range(100):
        phase = rng.uniform(0,90)
        angles = [phase+90*i for i in range(4)] + [rng.uniform(0,360) for _ in range(rng.randint(1,10))]
        rows = [dict(angle=a,energy=rng.uniform(0.4,1.8),family=f'N{i}') for i,a in enumerate(angles)]
        shifted = [dict(r,energy=r['energy']+0.07*math.cos(math.radians(r['angle']))-
                        0.11*math.sin(math.radians(r['angle']))) for r in rows]
        inputs.extend([rows, shifted, [dict(r,energy=2*r['energy']) for r in rows]])
    results = run('batch',inputs)
    records = []
    for i in range(0,len(inputs),3):
        base,shifted,doubled = results[i:i+3]
        ref = reference(inputs[i])
        length = lambda s: np.array([r['length'] for r in s['faces']])
        perimeter = base['perimeter']
        errors_case = dict(area=abs(base['area']/ref['area']-1),
            qhull_length=np.max(np.abs(length(base)-ref['lengths']))/perimeter,
            shift_length=np.max(np.abs(length(shifted)-length(base)))/perimeter,
            double_length=np.max(np.abs(length(doubled)-2*length(base)))/perimeter,
            double_area=abs(doubled['area']/(4*base['area'])-1))
        records.append(dict(id=i//3,inputs=inputs[i],reference=ref,
            actual=dict(area=base['area'],length=length(base).tolist()),
            shifted=dict(area=shifted['area'],length=length(shifted).tolist()),
            doubled=dict(area=doubled['area'],length=length(doubled).tolist()),errors=errors_case))
    save(out,'random-cases.json',records)
    maxima = {key:max(r['errors'][key] for r in records) for key in records[0]['errors']}
    summary = dict(seed=710221, random_cases=len(records), analytic_points=len(cases),
                   transition_errors=errors, maxima=maxima, versions=dict(
                   python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
                   node=subprocess.check_output(['node','--version'],text=True).strip()))
    save(out,'summary.json',summary)
    print(json.dumps(summary,indent=2))
    assert max(errors) <= 1e-7 and all(z['observed_count']==z['expected_count'] for z in cases), cases
    assert max(maxima.values()) <= 1e-9, maxima

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    experiment(parser.parse_args().out)
