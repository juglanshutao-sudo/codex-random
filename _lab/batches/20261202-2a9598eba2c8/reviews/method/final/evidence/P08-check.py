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
        windows=[]
        previous=None
        for i,page in enumerate(pdf):
            xy=[]; joins=[]; witnesses=[]
            for item in page.get_drawings(extended=True):
                if item["type"]=="clip":
                    box=item["scissor"]; windows.append((box.y1-box.y0)*25.4/72)
                    continue
                for cmd,*pts in item["items"]:
                    if cmd!="l":continue
                    a,b=pts
                    dx=(b.x-a.x)*25.4/72;dy=(b.y-a.y)*25.4/72
                    if abs(abs(dx)-100)<.002 and abs(dy)<.002:xy.append("X")
                    if abs(abs(dy)-100)<.002 and abs(dx)<.002:xy.append("Y")
                    if abs((a.x+b.x)*25.4/144-25)<.002 and abs(dy)<.002:
                        if abs(dx-6)<.002:joins.append(a.y*25.4/72)
                        if abs(dx-4)<.002:witnesses.append(a.y*25.4/72)
            if i:
                prev_cross,prev_witness=previous
                step=prev_cross-min(joins);overlap=windows[i-1]-step
                ab=prev_cross-prev_witness+min(witnesses)-min(joins)
                print(f"seam {i}: prior cross {prev_cross:.6f}, next cross {min(joins):.6f}, previous window {windows[i-1]:.6f}, overlap {overlap:.6f}, witness span {ab:.6f} mm")
                assert abs(overlap-20)<.002 and abs(ab-50)<.002
            if i+1<len(pdf):previous=(max(joins),max(witnesses))
            assert set(xy)=={"X","Y"}
        assert max(windows)-min(windows)<.002
        print(len(pdf),"PDF pages; each has measured 100 mm X and Y; equal measured windows",windows)
    result=json.loads(call("measure","--spec",job/"spec.json","--string","9","--fret","24"))
    assert abs(result["remaining_mm"]-621/4)<1e-8
    print("279 SVG intersections; maximum fret-to-ideal point distance",max_error,"mm")
    replay=root/"replay"
    call("build","--spec",job/"spec.json","--out",replay)
    assert all((replay/p.name).read_bytes()==p.read_bytes() for p in job.iterdir())
    reject=root/"bad"
    call("build","--frets","10","--neutral","11","--out",reject,code=2)
    assert not reject.exists()
    check=job/"bench-check.csv"; filled=root/"measure.csv"
    with check.open() as handle: rows=list(csv.DictReader(handle))
    flags=["check-print","--spec",job/"spec.json","--readings",filled,"--tolerance-mm","0.2"]
    def sheet(status):
        with filled.open("w",newline="") as handle:
            writer=csv.DictWriter(handle,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
        r=subprocess.run([sys.executable,"fan_datum.py",*map(str,flags)],capture_output=True,text=True)
        assert r.returncode==status,r.stdout+r.stderr
        if status!=2:
            report=json.loads(r.stdout);print("paper-check",status,report["status"],"missing",report["missing"],"failed",report["failed"])
        else:print("paper-check",status,r.stderr.strip())
    for row in rows:row["measured_mm"]=row["target_mm"]
    sheet(0)
    rows[0]["measured_mm"]=""
    sheet(3)
    rows[1]["measured_mm"]="99.75"
    sheet(1)
    rows[1]["target_mm"]="101.10"
    sheet(2)
