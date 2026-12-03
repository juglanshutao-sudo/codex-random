"""Independent SVG endpoint, midpoint, arc length and artboard checks."""
import json, math, pathlib, xml.etree.ElementTree as ET
from svgpathtools import parse_path
root=pathlib.Path(__file__).resolve().parents[1]
worst=0.
arcs=0
for doc_path in sorted((root/'examples').glob('*.quill.json')):
    d=json.loads(doc_path.read_text())
    v=[complex(*point) for point in d['vertices']]
    svg=ET.parse(doc_path.with_suffix('').with_suffix('.svg')).getroot()
    paths=svg.findall('.//{http://www.w3.org/2000/svg}path')
    assert len(paths)==len(d['pens'])
    box=list(map(float,svg.attrib['viewBox'].split()))
    assert svg.attrib['width'].endswith('mm') and svg.attrib['height'].endswith('mm')
    for pen,path in zip(d['pens'],paths):
        seg=list(parse_path(path.attrib['d']))
        at=complex(*pen['at'])
        j=0
        hinge=abs(v[1]-v[0])
        for k in range(len(v)*d['cycles']):
            i=(k+1)%len(v)
            incoming=v[i]-v[i-1]
            outgoing=v[(i+1)%len(v)]-v[i]
            theta=math.atan2((outgoing/incoming).imag,(outgoing/incoming).real)
            a=(at-v[i])*incoming.conjugate()/abs(incoming)
            if a!=0:
                arc=seg[j]
                assert type(arc).__name__=='Arc' and arc.sweep
                for t in [0,.23,.5,.79,1]:
                    world=hinge+a*complex(math.cos(theta*t),-math.sin(theta*t))
                    actual=arc.point(t)
                    worst=max(worst,abs(actual-world.conjugate()))
                    assert box[0]<actual.real<box[0]+box[2] and box[1]<actual.imag<box[1]+box[3]
                assert abs(arc.length()-abs(a)*theta)<1e-5
                j+=1
            hinge+=abs(outgoing)
        assert j==len(seg)
        arcs+=j
    print(doc_path.name, len(paths),'layers checked')
print('independently parsed arcs',arcs,'max sampled position error (mm)',worst)
assert worst<1e-5
