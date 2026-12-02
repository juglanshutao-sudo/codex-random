"""Recalculate XYZ and Lab directly from the published raw spectral tables."""
import csv
import hashlib
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data, evidence = root / 'data', root / 'evidence'
files = ['CIE_xyz_1931_2deg.csv', 'CIE_std_illum_D65.csv', 'CIE_std_illum_A_1nm.csv']
verified = {}
for name in files:
    md = json.loads(next(data.glob(name + '_metadata*.json')).read_text())
    digest = hashlib.sha256((data / name).read_bytes()).hexdigest()
    assert digest in [record['checksum'] for record in md['checksums']]
    assert md['rightsList'][0]['rightsIdentifier'] == 'CC BY-SA 4.0'
    verified[name] = digest

def table(name):
    with (data / name).open() as stream:
        return {int(w): list(map(float, cols)) for w, *cols in csv.reader(stream)}

curves, daylight, tungsten = map(table, files)
experiment = json.loads((evidence / 'default-experiment.json').read_text())
grid = list(range(360,831))
def measure(illuminant, r):
    normalization = math.fsum(illuminant[w][0]*curves[w][1] for w in grid)
    return [100*math.fsum(v*illuminant[w][0]*curves[w][j] for w,v in zip(grid,r))/normalization for j in range(3)]

def lab(xyz, white):
    def f(t):
        return t**(1/3) if t>(6/29)**3 else t/(3*(6/29)**2)+4/29
    x,y,z = [f(v/d) for v,d in zip(xyz,white)]
    return [116*y-16,500*(x-y),200*(y-z)]

result = {}
for name,light,expected in [('D65',daylight,[.31272,.32903]),('A',tungsten,[.44757,.40745])]:
    white = measure(light,[1]*471)
    xy = [v/sum(white) for v in white[:2]]
    assert max(abs(a-b) for a,b in zip(xy,expected)) < .0001
    xyz = [measure(light,r) for r in experiment['reflectance']]
    labs = [lab(v,white) for v in xyz]
    result[name] = {'white_xyz':white,'white_xy':xy,'XYZ':xyz,'Lab':labs,'deltaE76':math.dist(*labs)}
assert result['D65']['deltaE76']<1e-6 and result['A']['deltaE76']>3
js = next(t for t in json.loads((evidence/'v0.json').read_text())['trials'] if (t['reference'],t['target'],t['variant'])==('D65',48,1))
assert abs(result['A']['deltaE76']-js['opposite'])<1e-9
(evidence/'independent.json').write_text(json.dumps({'sha256':verified,'results':result},indent=2)+'\n')
print('Independent ΔE76',*[result[n]['deltaE76'] for n in ['D65','A']])
