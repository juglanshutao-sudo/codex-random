"""Read exported paper marks and compare the gauge to a 3D ridge-normal section."""
import json
from math import acos, degrees, dist, hypot
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree.ElementTree import parse
from verify import command


def dot(v,w):
    return sum(i*j for i,j in zip(v,w))


def diff(x,y):
    return [a-b for a,b in zip(x,y)]


def unit(v):
    return [x/hypot(*v) for x in v]


def angle(v,w):
    return degrees(acos(max(-1,min(1,dot(unit(v),unit(w))))))


def cut(svg,key):
    return [list(map(float,s.split(','))) for s in svg.find(f".//*[@id='{key}']").get('points').split()]


def stroke(svg,key):
    el=svg.find(f".//*[@id='{key}']")
    return [[float(el.get(axis+n)) for axis in 'xy'] for n in '12']


def area(a,b,p):
    u,v=diff(b,a)
    s,t=diff(p,a)
    return u*t-v*s


def check(folder,name):
    m=json.loads((folder/'dimensions.json').read_text())
    s,e=m['seam_xyz_mm']
    axis=unit(diff(e,s))
    radials=[]
    stations=[]
    for panel in m['panels']:
        ident=panel['id']
        # Orthogonally drop a non-seam corner to the 3D ridge on each side.
        corner=next(p for p in panel['xyz_mm'] if p not in (s,e))
        radius=diff(corner,s)
        radials.append([x-dot(radius,axis)*u for x,u in zip(radius,axis)])
        svg=parse(folder/f'face-{ident}.svg')
        polygon=cut(svg,'cut-'+ident)
        p,q=stroke(svg,'seam-'+ident)
        length=dist(p,q)
        used=[el.get('id') for el in svg.iter() if el.get('id','').startswith('mark-')]
        assert used==['mark-1','mark-2','mark-2-companion'],used
        s_on=[]
        for key in used:
            start,end=stroke(svg,key)
            tangent=unit(diff(q,p))
            along=dot(diff(start,p), tangent)
            assert abs(along-dist(start,p))<1e-8
            assert abs(dot(diff(end,start),tangent))<1e-6
            assert dist(start,end)>=.65
            edges=list(zip(polygon,polygon[1:]+polygon[:1]))
            signs=[area(a,b,end) for a,b in edges]
            assert min(signs)>-1e-6 or max(signs)<1e-6
            s_on.append(along)
        assert abs(s_on[0]/length-.27)<1e-8 and abs(s_on[1]/length-.66)<1e-8
        assert abs(s_on[2]-s_on[1]-1.1)<1e-7
        stations.append(s_on)
    assert max(abs(x-y) for x,y in zip(*stations))<2e-6
    svg=parse(folder/'angle-gauge.svg')
    outline=cut(svg,'gauge-cut')
    tip,left,right=outline[0],outline[1],outline[-1]
    for i,point in enumerate((left,right),1):
        start,end=stroke(svg,f'contact-{i}')
        assert dist(start,tip)<1e-7 and dist(end,point)<1e-7
        assert abs(dist(start,end)-65)<1e-7
    actual=angle(diff(left,tip),diff(right,tip))
    expected=angle(*radials)
    assert abs(actual-expected)<2e-7,(actual,expected)
    assert dist(*stroke(svg,'check-50'))==50
    body=' '.join(svg.getroot().itertext())
    assert ('unprinted backs (mountain)' if m['envelope']=='lower' else 'printed faces (valley)') in body
    print(f'{name} {m["envelope"]}: stations from same endpoint {stations[0]}; '
          f'3D section {expected:.8f}°, cut gauge {actual:.8f}°.')


def main():
    with TemporaryDirectory() as temp:
        base=Path(temp)
        for name in ('pavilion','sliver'):
            m=json.loads(Path(f'examples/{name}.json').read_text())
            for mode in ('lower','upper'):
                source=base/'source.json'
                source.write_text(json.dumps(dict(m,envelope=mode)))
                folder=base/(name+'-'+mode)
                result=command(source,folder)
                assert result.returncode==0,result.stderr
                check(folder,name)
        # Although total face thickness exceeds one millimetre, the first station
        # here has under 0.65 mm of usable paper inside the cut.
        m['boundary'][-1]=[98,1.2]
        source.write_text(json.dumps(m))
        result=command(source,base/'too-thin')
        assert result.returncode==2 and 'registration' in result.stderr and not (base/'too-thin').exists(),result
        print(result.stderr.strip())
    print('PASS: retained single/double ticks, signed assembly side, physical gauge cut matched to two independent section rays.')


if __name__=='__main__':
    main()
