import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

def cli(*args):
    return subprocess.run([sys.executable,"-B","quad_stencil.py",*map(str,args)],text=True,capture_output=True)

def points(path):
    return [tuple(map(float,line.split()[1:])) for line in path.read_text().splitlines() if line.startswith("v ")]

def geom(p):
    return "".join("v "+" ".join(map(str,v))+"\n" for v in p)+"f 1 2 3\nf 1 3 4\n"

with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    src=d/"fold.obj"
    cage=[(0,0,1),(2,0,0),(2,2,2),(-1,3,-1)]
    src.write_text(geom(cage))
    outputs={}
    for sharp in (0,1,2):
        dst=d/str(sharp)
        opts=["--crease","1,3","--sharp-levels",sharp] if sharp else []
        cp=cli("build",src,"--levels",2,*opts,"--out",dst)
        assert cp.returncode==0,cp.stderr
        pts=points(dst/"mesh.obj")
        outputs[sharp]=pts
        row=json.loads(cli("query",dst/"stencils.json",1).stdout)["weights"]
        print("sharp",sharp,"vertices",len(pts),"point1",pts[0],"weights",row)
    # p1 has two sharp boundary directions plus the marked interior diagonal.
    assert outputs[2][0]==cage[0]
    # When sharpness expires after the first level, the boundary rule uses first-level edge midpoints.
    expected=tuple(.875*a+.0625*b+.0625*c for a,b,c in zip(cage[0],cage[1],cage[3]))
    assert outputs[1][0]==expected and outputs[0][0]!=expected
    assert len(outputs[2])==33
    dst=d/"2"
    fresh=d/"fresh"
    edit=d/"edited.obj"
    edited=list(cage)
    edited[2]=(4,1,11)
    edit.write_text(geom(edited))
    replay=d/"replayed.obj"
    assert cli("replay",dst/"stencils.json",edit,"--out",replay).returncode==0
    assert cli("build",edit,"--crease","3,1","--sharp-levels",2,"--levels",2,"--out",fresh).returncode==0
    predicted=points(replay)
    rebuilt=points(fresh/"mesh.obj")
    maxerr=max(math.dist(a,b) for a,b in zip(predicted,rebuilt))
    assert maxerr==0
    print("edited/reversed crease max Euclidean error",maxerr,"on",len(predicted),"points")
    for label,opts in (("boundary",["--crease","1,2"]),("duplicate",["--crease","1,3,1"])):
        cp=cli("build",src,*opts,"--out",d/label)
        assert cp.returncode==2 and not (d/label).exists()
        print(label,cp.returncode,cp.stderr.strip())
    png=Path("reviews/independent-final-fold.png").resolve()
    c=subprocess.run(["inkscape",str(dst/"preview.svg"),"--export-type=png","--export-filename="+str(png)],capture_output=True)
    assert c.returncode==0

