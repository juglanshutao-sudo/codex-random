"""Reconstruct true lengths from the inputs and read the *drawn* SVG points."""
from pathlib import Path
import csv, json, math, subprocess, sys, xml.etree.ElementTree as ET

def read_svg(raw):
    doc=ET.fromstring(raw)
    ns={'s':'http://www.w3.org/2000/svg'}
    def find(id):
        return doc.find(".//*[@id='"+id+"']")
    def points(name):
        return [tuple(map(float,s.split(','))) for s in find(name).get('points').split()]
    def line(el):
        return tuple((float(el.get('x'+i)),float(el.get('y'+i))) for i in ['1','2'])
    p=json.loads(doc.find('s:metadata',ns).text)
    B,U=points('bottom-rim'),points('upper-rim')
    x,y,w,h=map(float,doc.get('viewBox').split())
    assert doc.get('width')==f'{int(w)}mm' and doc.get('height')==f'{int(h)}mm'
    assert all(x<=a<=x+w and y<=b<=y+h for a,b in B+U)
    assert math.dist(*line(find('scale-50mm')))==50
    n=p['n']
    def ring(R,tx,ty,z):
        out=[]
        for i in range(n+1):
            t=math.radians(p['angle']+i*360/n)
            out.append((tx+R*math.cos(t),ty+R*math.sin(t),z))
        return out
    b,u=ring(p['D']/2,0,0,0),ring(p['d']/2,p['dx'],p['dy'],p['h'])
    assert len(B)==len(U)==n+1
    expected=[]
    for i in range(n):
        def side(a,b,c):
            return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        assert side(U[i],B[i+1],B[i])*side(U[i],B[i+1],U[i+1])<0
        if i:
            assert side(B[i],U[i],U[i-1])*side(B[i],U[i],B[i+1])<0
        for flat,xyz in [([B[i],B[i+1],U[i]],[b[i],b[i+1],u[i]]),([U[i],U[i+1],B[i+1]],[u[i],u[i+1],b[i+1]])]:
            for j in range(3):
                expected.append((math.dist(flat[j],flat[(j+1)%3]),math.dist(xyz[j],xyz[(j+1)%3])))
    for i in (0,n):
        seam=line(doc.find(".//*[@data-seam='"+str(i)+"']"))
        assert seam==(B[i],U[i])
    err=max(abs(a-b) for a,b in expected)
    assert err < .000002
    assert abs(math.dist(B[0],U[0])-math.dist(B[n],U[n]))<.000002
    assert math.dist(B[0],B[n])>.001 and math.dist(U[0],U[n])>.001
    if p['tab']:
        a,q,_,d=points('allowance')
        assert abs(abs((d[0]-a[0])*(q[1]-a[1])-(d[1]-a[1])*(q[0]-a[0]))/math.dist(a,d)-p['tab'])<.000002
    gens=[math.dist(a,b) for a,b in zip(B,U)]
    return dict(n=n,checked=len(expected),max_svg_error_mm=err,min_generator_mm=min(gens),max_generator_mm=max(gens),seam_mm=gens[0],gap_mm=p['D']*math.pi-sum(map(math.dist,B[1:],B[:-1]))),expected

def make(p):
    code="const fs=require('fs'),vm=require('vm');const c=fs.readFileSync('geometry.js','utf8')+fs.readFileSync('drawing.js','utf8');console.log(vm.runInNewContext(c+';Drawing.svg(Gore.unfold('+process.argv[1]+'))'));"
    return subprocess.check_output(['node','-e',code,json.dumps(p)])

if __name__=='__main__':
    if len(sys.argv)>1:
        print(json.dumps(read_svg(Path(sys.argv[1]).read_bytes())[0],indent=2))
        raise SystemExit
    default=json.loads(Path('examples/flush.json').read_text())['params']
    scenarios={'twelve':dict(n=12),'fortyeight':dict(n=48),'opposite':dict(angle=180),'scaled':dict(D=450,d=225,h=300,dx=112.5,tab=15),'pipe':dict(D=80,d=80,h=75,dx=0,n=12,tab=0),'skew':dict(dx=-45,dy=56,angle=-112,n=11)}
    results={k:read_svg(make(default|v))[0] for k,v in scenarios.items()}
    results['svg_download'],edges=read_svg(Path('examples/flush.svg').read_bytes())
    with open('examples/flush.csv') as f:
        export=list(csv.DictReader(f))
    assert len(export)==len(edges)
    for (flat,true),row in zip(edges,export):
        assert abs(flat-float(row['flat_mm']))<.000002 and abs(true-float(row['true_mm']))<.000001
    base=results['svg_download']
    assert abs(base['min_generator_mm']-200)<.000002 and abs(base['max_generator_mm']-250)<.000002
    assert results['fortyeight']['gap_mm']<results['twelve']['gap_mm']
    assert abs(results['opposite']['seam_mm']-250)<.000002
    assert abs(results['scaled']['gap_mm']-base['gap_mm']*1.5)<.00001
    print(json.dumps(results,indent=2))
