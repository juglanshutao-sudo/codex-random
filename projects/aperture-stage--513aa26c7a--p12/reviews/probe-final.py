"""Fold a fresh multi-span fixture and check two ends plus an intermediate request."""
import json,math,subprocess,sys,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
def cli(*args):
    return subprocess.run([sys.executable,"-B","stage.py",*map(str,args)],text=True,capture_output=True)
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp); src=d/"book"
    base=json.loads(Path("examples/fold-limit.json").read_text())
    base["layers"]=[dict(base["layers"][0],name=f"Plate {i+1}",gap_before_mm=g) for i,g in enumerate((0,9,15,25))]
    src.write_text(json.dumps(base))
    for request in (0,.7,1):
        edited=d/f"edited{request}"; folder=d/f"out{request}"
        assert cli("edit",src,edited,"--opening",request).returncode==0
        res=cli("render",edited,folder);assert res.returncode==0
        report=json.loads((folder/"report.json").read_text())
        study=report["fold_study"]; case=study["cases"][0]
        assert math.isclose(study["first_contact_fraction"],.8)
        expected=max(.8,request)
        assert math.isclose(case["total_depth_mm"],49*expected)
        for gap,bay in zip((9,15,25),case["spans"]):
            assert math.isclose(bay["clearance_mm"],15-gap*math.sqrt(1-expected**2),abs_tol=1e-8)
        art=ET.parse(folder/"fold-study.svg")
        groups=[g for g in art.iter() if g.get("data-from-layer")]
        assert len(groups)==6
        rings=[g for g in groups if any(c.get("stroke")=="#a52c27" and c.tag.endswith("circle") for c in g)]
        assert len(rings)==(1 if request==1 else 2) and all(g.get("data-from-layer")=="3" for g in rings)
        print("requested",request,"actual",case["achieved_fraction"],"total depth",case["total_depth_mm"],"tip gaps",[round(s["clearance_mm"],3) for s in case["spans"]],"red rings",len(rings))
        if request==.7 and len(sys.argv)>1:
            Path(sys.argv[1]).write_bytes((folder/"fold-study.svg").read_bytes())
    bad=cli("edit",src,d/"bad","--opening","1.01")
    print("invalid opening",bad.returncode,bad.stderr.strip(),"created",(d/"bad").exists())
    assert bad.returncode==2 and not (d/"bad").exists()
