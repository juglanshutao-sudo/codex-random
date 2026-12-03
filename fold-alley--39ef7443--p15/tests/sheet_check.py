"""Independent digital checks against emitted SVG XML and PDF paths. Requires PyMuPDF."""
import json
import math
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PT = 72/25.4


def parse_and_check(folder, stem, s):
    doc = ET.parse(folder/(stem+".svg")).getroot()
    assert (doc.get("width"),doc.get("height"),doc.get("viewBox")) == ("297mm","210mm","0 0 297 210")
    paths = doc.findall("{http://www.w3.org/2000/svg}polyline")
    def points(p):
        return [tuple(map(float,v.split(","))) for v in p.get("points").split()]
    cuts = [p for p in paths if p.get("data-kind")=="cut"]
    assert len(cuts)==2*len(s["buildings"])
    spine = [points(p) for p in paths if p.get("data-kind")=="valley" and not p.get("data-id")]
    assert math.isclose(sum(pair[1][0]-pair[0][0] for pair in spine),297-sum(b["w"] for b in s["buildings"]))
    blocked=set()
    for b in s["buildings"]:
        x,w,d,h=(b[k] for k in ("x","w","d","h"))
        own=[p for p in paths if p.get("data-id")==b["id"]]
        expected=[[(X,105-h),(X,105+d)] for X in (x,x+w)]
        assert [points(p) for p in own if p.get("data-kind")=="cut"]==expected
        folds=[p for p in own if p.get("data-kind") in ("valley","mountain")]
        assert [points(p) for p in folds]==[[(x,y),(x+w,y)] for y in (105-h,105-h+d,105+d)]
        assert [p.get("stroke-dasharray") for p in folds]==["2 1.25","4 1 0.6 1","2 1.25"]
        for (X,Y),(_,Z) in expected:
            for yy in range(Y,Z):
                blocked.add((X,yy))
    # One node per 1 mm² material cell. Only cuts disconnect neighbouring cells.
    seen={(0,0)}
    queue=deque(seen)
    while queue:
        x,y=queue.popleft()
        for X,Y in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if not(0<=X<297 and 0<=Y<210) or (X,Y) in seen: continue
            if y==Y and (max(x,X),y) in blocked: continue
            seen.add((X,Y));queue.append((X,Y))
    assert len(seen)==297*210
    with fitz.open(folder/(stem+".pdf")) as pdf:
        assert len(pdf)==1
        pg=pdf[0]; assert abs(pg.rect.width/PT-297)<1e-4 and abs(pg.rect.height/PT-210)<1e-4
        vectors=pg.get_drawings()
        assert len(vectors)==len(paths)
        for p,v in zip(paths,vectors):
            if p.get("data-kind")=="ink": continue
            pts=points(p);item=v["items"][0];assert item[0]=="l"
            assert all(math.dist((pos.x/PT,pos.y/PT),desired)<.001 for pos,desired in zip(item[1:],pts))
        assert pdf.metadata["title"]==s["title"]
        for text in ("50 mm",s["title"],"Printed face up","Close with print inside","Side cut","Valley fold","Mountain fold","Ink only"): assert text in pg.get_text()
        assert [p.get("data-kind") for p in paths if p.get("data-kind").startswith("sample-")]==["sample-cut","sample-valley","sample-mountain","sample-ink"]
    gauge=next(p for p in paths if p.get("data-kind")=="gauge")
    assert math.dist(*points(gauge))==50
    print(stem, len(cuts),"cuts",len(paths),"vector paths",len(seen),"connected material cells; SVG ↔ PDF structural endpoints <0.001 mm")


sample=json.loads((ROOT/"examples/mercer-lane.fold.json").read_text())
parse_and_check(ROOT/"examples","mercer-lane",sample)
with tempfile.TemporaryDirectory() as folder:
    folder=Path(folder)
    sample["buildings"][0].update({"w":47,"h":44,"d":31})
    (folder/"edit.json").write_text(json.dumps(sample))
    subprocess.run(["node","-e","const fs=require('node:fs'),A=require('./core'),p=process.argv[1],s=JSON.parse(fs.readFileSync(p+'/edit.json'));for(const t of ['svg','pdf'])fs.writeFileSync(p+'/edit.'+t,A[t](s))",str(folder)],cwd=ROOT,check=True)
    parse_and_check(folder,"edit",sample)
