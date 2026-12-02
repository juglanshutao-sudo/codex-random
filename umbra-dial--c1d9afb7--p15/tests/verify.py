"""Invoke the public CLI. Measure vector artwork and compare with an ENU shadow oracle."""
from math import atan2, degrees, dist, hypot, isclose
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import hashlib
import json
import subprocess
import sys

import fitz
from shadow_probe import shadow

ROOT = Path(__file__).resolve().parents[1]
PT = 72/25.4
def cli(*args,success=True,no_site=False):
    cmd = [sys.executable] + (["-S"] if no_site else []) + [str(ROOT/"umbra.py"),*map(str,args)]
    p=subprocess.run(cmd,capture_output=True,text=True)
    assert p.returncode==(0 if success else 2), (cmd,p.stdout,p.stderr)
    return p


def points(root,key):
    element=root.find(f".//*[@id='{key}']")
    return [tuple(map(float,v.split(","))) for v in element.attrib["points"].split()]


def equal(a,b,eps=2e-5):
    assert abs(a-b)<eps,(a,b)


def check_bundle(path,lat,r,style,paper):
    w,h = (210,297) if paper=="a4" else (215.9,279.4)
    f,g = [ET.parse(path/n).getroot() for n in ("01-dial.svg","02-gnomon.svg")]
    for root in (f,g):
        assert tuple(map(float,root.get("viewBox").split()))==(0,0,w,h)
        assert float(root.get("width")[:-2])==w and root.get("width").endswith("mm")
        assert float(root.get("height")[:-2])==h and root.get("height").endswith("mm")
        equal(dist(*points(root,"scale-x")),50)
        equal(dist(*points(root,"scale-y")),20)
        for el in root:
            if el.get("points"):
                for v in el.get("points").split():
                    x,y = map(float,v.split(","))
                    assert 8<=x<=w-8 and 8<=y<=h-8
    A,B=points(f,"mount")
    low,tip,foot,*_=points(g,"gnomon-outline")
    equal(dist(low,tip),style)
    equal(degrees(atan2(foot[1]-tip[1],foot[0]-low[0])),abs(lat))
    equal(dist(A,B),dist(foot,low))
    equal(dist(*points(g,"fold")),dist(A,B))
    slit=points(g,"tab-slit")
    equal(slit[1][0],(low[0]+foot[0])/2)
    equal(slit[1][1],foot[1])
    outline=points(f,"plate-outline")
    equal(max(x for x,y in outline)-min(x for x,y in outline),2*r)
    count=0
    worst=0
    for i in range(49):
        minute=360+15*i
        t=minute/60
        if f.find(f".//*[@id='tick-{minute}']") is None:
            assert minute % 60, "whole-hour tick missing"
            continue
        end=points(f,f"tick-{minute}")[-1]
        vx,vy=end[0]-A[0],end[1]-A[1]
        length=hypot(vx,vy)
        if t==int(t):
            first,last=points(f,f"hour-{int(t):02d}")
            assert dist(A,first)<2e-6
            equal(atan2(vx,-vy),atan2(last[0]-A[0],A[1]-last[1]))
        for d in [-23.44,-15,0,15,23.44]:
            oracle=shadow(lat,t,d)
            if oracle:
                err=dist((vx/length,vy/length),oracle)
                assert err<1e-7, (lat,t,d,err)
                worst=max(worst,err)
                count+=1
    assert ("TRUE NORTH" if lat>0 else "TRUE SOUTH") in list(f.itertext())
    if not (path/"field-plates.pdf").exists():
        return count,worst
    with fitz.open(path/"field-plates.pdf") as doc:
        assert len(doc)==2
        for p in doc:
            equal(p.rect.width/PT,w,1e-3)
            equal(p.rect.height/PT,h,1e-3)
            # Text bounding boxes include individual glyph extents after font embedding.
            bounds=[d["rect"] for d in p.get_drawings()]
            bounds.extend(fitz.Rect(word[:4]) for word in p.get_text("words"))
            for box in bounds:
                assert box.x0>=7*PT and box.y0>=7*PT
                assert box.x1<(w-7)*PT and box.y1<(h-7)*PT,box
            segs=[item for drawing in p.get_drawings() for item in drawing["items"] if item[0]=="l"]
            for measured in [50,20]:
                assert any(isclose(abs(z-a)/PT,measured,abs_tol=.001) for _,a,z in segs)
    return count,worst


def main():
    cases=[("oxford",51.75,81,62,"a4"),("cape-town",-33.925,78,66,"letter"),
           ("low",3.5,92,84,"a4"),("near-pole",-83,94.95,85,"letter"),
           ("small",38,58,20,"a4"),("north-mirror",33.925,78,66,"a4"),
           ("south-low",-3.5,92,84,"a4"),("south-small",-38,58,20,"letter")]
    # Published NASA 38-degree morning hour line table, rounded to 0.1 degrees.
    for hour, published in enumerate([66.5,46.8,31.6,19.6,9.4], start=7):
        x,y=shadow(38,hour,0)
        equal(abs(degrees(atan2(x,-y))),published,.05)
    results=[]
    with TemporaryDirectory() as temp:
        base=Path(temp)
        for name,lat,r,style,paper in cases:
            out=base/name
            cli("--latitude",lat,"--radius",r,"--style",style,"--paper",paper,"--out",out)
            count,worst=check_bundle(out,lat,r,style,paper)
            if (ROOT/"examples"/name).is_dir():
                for filename in ("field-plates.pdf","01-dial.svg","02-gnomon.svg"):
                    sample=ROOT/"examples"/name/filename
                    assert sample.read_bytes()==(out/sample.name).read_bytes(),sample
            results.append({"case":name,"daylit_shadow_projections":count,
                            "max_unit_direction_error":worst,"pdf_pages":2})
        invalid=[("--latitude",v) for v in [0,90,-90,91,"nan","inf",.1,89]]
        invalid.extend([("--radius",57.99),("--radius",92.01),("--style",12),("--style",73)])
        for flag,val in invalid:
            out=base/"invalid"
            cli("--latitude",38,flag,val,"--out",out,success=False)
            assert not out.exists()
        p=base/"oxford"/"field-plates.pdf"
        before=hashlib.sha256(p.read_bytes()).digest()
        cli("--latitude",50,"--out",p.parent,success=False)
        assert hashlib.sha256(p.read_bytes()).digest()==before
        out=base/"standalone"
        cli("--latitude",38,"--out",out,"--svg-only",no_site=True)
        assert sorted(f.suffix for f in out.iterdir())==[".svg",".svg"]
    print(json.dumps({"cases":results,"invalid_inputs_rejected":len(invalid),
                      "existing_destination_preserved":True,"stdlib_only_svg":True,
                      "reproducible_checked_in_examples":sum((ROOT/"examples"/c[0]).is_dir() for c in cases)},indent=2))


if __name__=="__main__":
    main()
