"""Run as python verify.py from the project. Check actual serialized sheets."""
import json
from itertools import combinations
from math import dist, isclose
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET


def command(source,output):
    return subprocess.run([sys.executable,'-B','hiptrace.py',str(source),str(output)],
                          text=True,capture_output=True)


def inspect(model, folder):
    data = json.loads((folder/'dimensions.json').read_text())
    points3 = data['seam_xyz_mm']
    print('space endpoints (model mm)',points3)
    for point in points3:
        for a,b,c in model['planes']:
            assert abs(point[2]-(a*point[0]+b*point[1]+c)) < 1e-6
    # Closed form for the pavilion's boundary intersection with y=0 and y=3000.
    assert points3==[[1687.5,0,928.125],[2625,3000,1893.75]]
    for panel, coeff in zip(data['panels'], model['planes']):
        name = panel['id']
        svg = ET.parse(folder/f'face-{name}.svg').getroot()
        assert (svg.get('width'),svg.get('height'),svg.get('viewBox')) == ('210mm','297mm','0 0 210 297')
        polygon = svg.find(f".//*[@id='cut-{name}']")
        points = [tuple(map(float,p.split(','))) for p in polygon.get('points').split()]
        xyz = panel['xyz_mm']
        # Cross-check every original vertex height and all pairwise distances from cut geometry.
        for x,y,z in xyz:
            assert isclose(coeff[0]*x + coeff[1]*y + coeff[2], z, abs_tol=1e-7)
        errors = [abs(dist(points[i],points[j])*model['scale']-dist(xyz[i],xyz[j]))
                  for i,j in combinations(range(len(xyz)),2)]
        assert max(errors) < .0001
        def segment(key):
            line=svg.find(f".//*[@id='{key}']")
            return [tuple(float(line.get(axis+n)) for axis in 'xy') for n in ('1','2')]
        p,q=segment(f'seam-{name}')
        i,j = panel['seam_indices']
        assert {p,q} == {points[i],points[j]} and (i-j)%len(points) in (1,len(points)-1)
        assert abs(dist(p,q)*model['scale']-dist(*points3)) < .0001
        print(f'{name}: measured outline seam {dist(p,q):.6f} mm; max pairwise model error {max(errors):.8f} mm')
        for index, t in enumerate((.27,.66),1):
            m,_=segment(f'mark-{index}')
            assert dist(m,[a+(b-a)*t for a,b in zip(p,q)]) < 1e-6
        assert dist(*segment('check-50'))==50


def main():
    model=json.loads(Path('examples/pavilion.json').read_text())
    with TemporaryDirectory() as temp:
        base=Path(temp)
        dest=base/'sheets'
        for envelope in ('lower','upper'):
            m=dict(model,envelope=envelope)
            source=base/'input.json'
            source.write_text(json.dumps(m))
            result=command(source,dest/envelope)
            assert result.returncode==0,result.stderr
            inspect(m,dest/envelope)
            assert command(source,dest/envelope).returncode==0
        square=[[0,0],[100,0],[100,100],[0,100]]
        cases=[('coincident',[[0,0,1],[0,0,1]],'Coincident'),('parallel',[[0,0,1],[0,0,0]],'Parallel'),
               ('point',[[1,1,0],[0,0,0]],'corner'),('edge',[[0,1,0],[0,0,0]],'boundary edge'),
               ('outside',[[1,0,1],[0,0,0]],'outside')]
        bad=[(name,dict(boundary=square,planes=planes,scale=25),message) for name,planes,message in cases]
        bad.extend([('bowtie',dict(model,boundary=[square[i] for i in (0,2,1,3)]),'convex'),
                    ('fit',dict(model,scale=2),'exceeds'),('scale',dict(model,scale=0),'positive')])
        for name,m,message in bad:
            source.write_text(json.dumps(m))
            output=base/name
            result=command(source,output)
            assert result.returncode==2 and message in result.stderr and not output.exists(),result
            print(name,result.stderr.strip())
    print('PASS: both envelopes, exported outlines, marks, scale bar, idempotent rerun and eight rejected cases.')


if __name__=='__main__':
    main()
