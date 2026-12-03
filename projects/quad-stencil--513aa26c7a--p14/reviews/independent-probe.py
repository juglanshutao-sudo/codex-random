"""Exercise build, exported geometry, stencil query/replay and the real preview."""
import argparse
import collections
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

def cli(*args):
    return subprocess.run([sys.executable, "-B", "quad_stencil.py", *map(str,args)],
                          capture_output=True, text=True)

def write_obj(path, points, faces):
    path.write_text("".join("v %s\n" % " ".join(map(str,p)) for p in points) +
                    "".join("f %s\n" % " ".join(map(str,f)) for f in faces))

def read_obj(path):
    split = [line.split() for line in path.read_text().splitlines()]
    return ([tuple(map(float,s[1:])) for s in split if s and s[0] == "v"],
            [tuple(map(int,s[1:])) for s in split if s and s[0] == "f"])

def build(src, target, level, rule):
    out = cli("build",src,"--out",target,"--levels",level,"--boundary",rule)
    assert out.returncode == 0, out.stderr
    print(target.name, out.stdout.strip().split(": ")[-1])
    return read_obj(target/"mesh.obj")

def edge_counts(faces):
    dirs = collections.defaultdict(list)
    for f in faces:
        assert len(f)==4
        for a,b in zip(f,f[1:]+f[:1]):
            dirs[tuple(sorted([a,b]))].append(a<b)
    assert all(len(v)==1 or sorted(v)==[False,True] for v in dirs.values())
    return collections.Counter(map(len,dirs.values()))

args=argparse.ArgumentParser()
args.add_argument("--png", type=Path)
opts=args.parse_args()
with tempfile.TemporaryDirectory() as folder:
    d=Path(folder)
    cage=d/"five.obj"
    points=[(0,0,3)]+[(math.cos(2*math.pi*i/5), math.sin(2*math.pi*i/5), 0) for i in range(5)]
    faces=[(1,2+i,2+(i+1)%5) for i in range(5)]
    write_obj(cage,points,faces)
    for rule in ("smooth","corners"):
        obj=d/f"one-{rule}"
        verts,quads=build(cage,obj,1,rule)
        assert math.dist(verts[0], (0,0,2))<1e-14
        assert math.dist(verts[1],(.75+.25*math.cos(2*math.pi/5),0,0))<1e-14
        print("valence-five center/rim", verts[:2],"edge incidences",dict(edge_counts(quads)))
        assert edge_counts(quads)=={1:10,2:25}
    obj=d/"three"
    verts,quads=build(cage,obj,3,"corners")
    edited=[(x+1.5*y-2, 2*z-x+3, z+y-4) for x,y,z in points]
    edited[3]=tuple(v+delta for v,delta in zip(edited[3],(2,-1,4)))
    edit=d/"edit.obj"
    write_obj(edit,edited,faces)
    target=d/"replay.obj"
    stencil=obj/"stencils.json"
    assert cli("replay",stencil,edit,"--out",target).returncode==0
    replayed,rf=read_obj(target)
    fresh,ff=build(edit,d/"fresh",3,"corners")
    assert rf==ff==quads
    rows=json.loads(stencil.read_text())["weights"]
    err=max(math.dist(replayed[j],tuple(sum(w*edited[i-1][k] for i,w in row) for k in range(3))) for j,row in enumerate(rows))
    rebuild=max(math.dist(x,y) for x,y in zip(replayed,fresh))
    total=max(abs(sum(w for _,w in row)-1) for row in rows)
    print("independent reconstruction",len(rows),"vertices",len(quads),"quads; errors (coords/rebuild/weights)",err,rebuild,total)
    assert max(err,rebuild,total)<1e-12
    queried=cli("query",stencil,17)
    assert queried.returncode==0 and json.loads(queried.stdout)["weights"]==rows[16]
    edit.write_text(edit.read_text().replace("f 1 2 3","f 1 3 2"))
    bad=cli("replay",stencil,edit,"--out",d/"invalid.obj")
    print("winding changed",bad.returncode,bad.stderr.strip())
    assert bad.returncode==2 and not (d/"invalid.obj").exists()
    # A perfectly regular square can sit in the reference camera's vertical viewing plane.
    u=(.8,-.6,0.)
    v=(.6*math.sqrt(1-.45**2),.8*math.sqrt(1-.45**2),.45)
    square=[(0,0,0),u,tuple(a+b for a,b in zip(u,v)),v]
    source=d/"oblique-square.obj"
    write_obj(source,square,[(1,2,3,4)])
    target=d/"oblique"
    vv,qq=build(source,target,1,"smooth")
    doc=ET.parse(target/"preview.svg")
    polygons=doc.findall(".//{*}polygon")
    spans=[]
    for poly in polygons:
        pts=[tuple(map(float,p.split(","))) for p in poly.attrib["points"].split()]
        spans.append([max(a)-min(a) for a in zip(*pts)])
    print("oblique orthonormal square source area=1, exported polygon bounding boxes (width,height)",spans)
    if opts.png:
        rendered=subprocess.run(["inkscape",str(target/"preview.svg"),"--export-type=png",
                              "--export-filename="+str(opts.png.resolve())],capture_output=True)
        assert rendered.returncode==0
