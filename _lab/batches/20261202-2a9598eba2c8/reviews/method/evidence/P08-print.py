"""Fresh geometry, SVG, PDF and reusable-spec check with no generator imports."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
import fitz

def call(*args,code=0):
    r=subprocess.run([sys.executable,"fan_datum.py",*map(str,args)],capture_output=True,text=True)
    assert r.returncode==code,r.stderr
    print(r.stdout.strip() or r.stderr.strip())
    return r.stdout
with TemporaryDirectory() as tmp:
    root=Path(tmp); job=root/"foundry"
    call("build","--treble","664","--bass","621","--strings","9","--frets","30","--neutral","13","--nut-spread","41","--bridge-spread","64","--out",job)
    xml=ElementTree.parse(job/"template.svg")
    lines={x.get("id"): tuple(float(x.get(k)) for k in ("x1","y1","x2","y2")) for x in xml.findall(".//{*}line")}
    assert abs(lines["fret-13"][1]-lines["fret-13"][3])<1e-6
    with (job/"measurements.csv").open() as f: rows=list(csv.DictReader(f))
    max_error=0
    for row in rows:
        s,k=int(row["string"]),int(row["fret"])
        x0,y0,x1,y1=lines[f"string-{s}"]
        ratio=1-2**(-k/12)
        x=x0+(x1-x0)*ratio; y=y0+(y1-y0)*ratio
        a,b,c,d=lines[f"fret-{k}"]
        perpendicular=abs((x-a)*(d-b)-(y-b)*(c-a))/math.hypot(c-a,d-b)
        max_error=max(max_error,perpendicular)
        assert perpendicular<2e-5 and abs(float(row["remaining_mm"])-math.hypot(x1-x,y1-y))<2e-5
    assert len(rows)==279
    with fitz.open(job/"a4-tiles.pdf") as pdf:
        last=None
        for i,page in enumerate(pdf):
            xy=[]; joins=[]
            for item in page.get_drawings():
                for cmd,*pts in item["items"]:
                    if cmd!="l":continue
                    a,b=pts
                    dx=(b.x-a.x)*25.4/72;dy=(b.y-a.y)*25.4/72
                    if abs(abs(dx)-100)<.002 and abs(dy)<.002:xy.append("X")
                    if abs(abs(dy)-100)<.002 and abs(dx)<.002:xy.append("Y")
                    if abs(dx-6)<.002 and abs((a.x+b.x)*25.4/144-25)<.002:
                        joins.append(a.y*25.4/72)
            if i:
                assert abs(last-min(joins)-214)<.002
            if i+1<len(pdf):
                last=max(joins)
            assert set(xy)=={"X","Y"}
        print(f"{len(pdf)} PDF pages, each has measured 100 mm X and Y; paired seam centres differ by 214 mm.")
    result=json.loads(call("measure","--spec",job/"spec.json","--string","9","--fret","24"))
    assert abs(result["remaining_mm"]-621/4)<1e-8
    print("279 SVG intersections; maximum fret-to-ideal point distance",max_error,"mm")
    replay=root/"replay"
    call("build","--spec",job/"spec.json","--out",replay)
    assert all((replay/p.name).read_bytes()==p.read_bytes() for p in job.iterdir())
    reject=root/"bad"
    call("build","--frets","10","--neutral","11","--out",reject,code=2)
    assert not reject.exists()
