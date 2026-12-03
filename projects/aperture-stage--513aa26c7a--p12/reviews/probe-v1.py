"""Run from project root. Geometry is tested through freshly exported files."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

def cli(*args):
    p=subprocess.run([sys.executable,"-B","stage.py",*map(str,args)],capture_output=True,text=True)
    return p.returncode,p.stdout,p.stderr

def digest_export(path):
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in path.iterdir()}

with tempfile.TemporaryDirectory() as work:
    d=Path(work)
    size=15
    gap=60
    scene={"format":"paper-stage/1","cell_mm":3,"eye":{"x_mm":7.5,"y_mm":7.5,"distance_mm":90},
           "layers":[{"name":"Entrance","ink":"#225566","gap_before_mm":0,"rows":["#####","#...#","#...#","#...#","#####"]},
                     {"name":"Dot","ink":"#c18757","gap_before_mm":gap,"rows":["#####","#...#","#.#.#","#...#","#####"]}]}
    src=d/"scene.json"
    src.write_text(json.dumps(scene))
    first=d/"first"
    rc,out,err=cli("render",src,first)
    assert rc==0,err
    report=json.loads((first/"report.json").read_text())
    assert math.isclose(report["front_open_mm2"],9**2)
    rear=report["layers"][1]
    assert rear["loose_components"]==[[[2,2]]]
    centre=next(c for c in rear["visible_cells"] if (c["x"],c["y"])==(2,2))
    assert math.isclose(centre["front_mm2"],(3*90/(90+60))**2)
    print("front open",report["front_open_mm2"],"rear loose",rear["loose_components"],"projected center area",round(centre["front_mm2"],4))
    change=d/"fixed.json"
    assert cli("edit",src,change,"--rect",2,6,3,3,3,"keep")[0]==0
    assert cli("render",change,d/"fixed")[0]==0
    corrected=json.loads((d/"fixed/report.json").read_text())
    assert not corrected["layers"][1]["loose_components"]
    print("one-cell paper bridge removes island")
    assert cli("edit",change,d/"eye.json","--eye",3,6,70)[0]==0
    assert cli("render",d/"eye.json",d/"side-eye")[0]==0
    moved=json.loads((d/"side-eye/report.json").read_text())
    assert moved["layers"][1]["visible_front_mm2"]!=corrected["layers"][1]["visible_front_mm2"]
    print("viewpoint shifts rear first-hit area",round(corrected["layers"][1]["visible_front_mm2"],3),"to",round(moved["layers"][1]["visible_front_mm2"],3))
    assert cli("render",d/"side-eye/scene.json",d/"reopen")[0]==0
    print("reopened package byte identical",digest_export(d/"side-eye")==digest_export(d/"reopen"))
    assert cli("edit",change,d/"bad.json","--rect",1,0,0,1,1,"hole")[0]==2
    combined=(first/"summary.md").read_text()+"\n"+" ".join(ET.parse(first/"assembly.svg").getroot().itertext())
    text=" ".join(combined.lower().split())
    print("assembly prescribes inward fold", "fold span middles inward" in text,"target gap",gap,"sheet width",size)
    print("nominal centre hinges each reach",gap/2,"inward on closure. First contact gap",round(math.sqrt(gap**2-size**2),3),"mm")
    print("safe example gap 9 mm vs width 15 mm", cli("edit",change,d/"narrow.json","--gap",2,9)[0])
    assert cli("render",d/"narrow.json",d/"short")[0]==0
