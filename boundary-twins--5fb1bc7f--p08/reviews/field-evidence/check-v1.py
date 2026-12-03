"""Independent CLI checks. From the project root: python3 /path/to/check.py"""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, io, json, shlex, subprocess, sys
root = Path.cwd()
tmp_dir = TemporaryDirectory()
tmp = Path(tmp_dir.name)
def run(*args, rc=None, details=True):
    command = [str(a) for a in args]
    p = subprocess.run(command, capture_output=True, text=True)
    print("$", shlex.join(command).replace(str(tmp), "$TMP"), "=>", p.returncode)
    if details:
        print((p.stdout + p.stderr).replace(str(tmp), "$TMP").strip())
    if rc is not None and p.returncode != rc:
        raise RuntimeError(f"expected {rc}: {p.stderr}")
    return p
def cli(script, *args, **kw):
    return run(sys.executable, "-B", script, *args, **kw)
def obj(path):
    return json.loads(Path(path).read_bytes())
def put(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False))
def records(path):
    with Path(path).open(newline="") as src:
        return list(csv.DictReader(src))
print(sys.version)
import copy, hashlib, xml.etree.ElementTree as ET
from zipfile import ZipFile
import ctypes, ctypes.util
lib=ctypes.CDLL(ctypes.util.find_library("geos_c"));lib.GEOSversion.restype=ctypes.c_char_p
print("GEOS",lib.GEOSversion().decode())
src = root/"examples/rp1810-02.geometry.gbxml"
rep = tmp/"baseline.json"
out = tmp/"baseline.csv"
cli("twins.py","scan",src,"--surface","aim0194","--json",rep,"--csv",out,rc=0)
cli("twins.py","show",rep,"--surface","aim0194",rc=0)
base=obj(rep)
by_id=lambda report:{r["surface"]:r for r in report["surfaces"]}
source=by_id(base)["aim0194"]
assert abs(source["common_m2"]-(10*.3048)**2)<1e-10
print("Original physical separator",source["area_m2"],"m2, compared with 10 ft by 10 ft.")
if len(sys.argv)>1:
    archive=Path(sys.argv[1])
    with ZipFile(archive) as z:
        original=z.read("02-040120 room.gbxml")
    print("Downloaded member:",hashlib.sha256(original).hexdigest())
    assert hashlib.sha256(original).hexdigest()=="2a24a460d0b26efb606ee37f07067f5e63fc0bde38a424f38322a6c0b40dccad"
    full=tmp/"original.gbxml"
    full.write_bytes(original)
    original_rep=tmp/"original.json"
    cli("twins.py","scan",full,"--surface","aim0194","--json",original_rep,rc=0,details=False)
    assert obj(original_rep)["surfaces"]==base["surfaces"]
    print(len(base["surfaces"]),"full-model and extraction surface results agree")
variant=tmp/"both.gbxml"
cli("scripts/make_variant.py",src,variant,"--fault","both",rc=0)
variant_report=tmp/"both.json"
cli("twins.py","scan",variant,"--issues","--json",variant_report,"--fail-on-issues",rc=1)
by=by_id(obj(variant_report))
assert by["aim0138"]["status"]=="wrong_neighbor" and by["aim0194"]["geometry_only"]==["aim0090"]
tree=ET.parse(src)
model=tree.getroot()
ns={"g":model.tag.split("}")[0][1:]}
campus=model.find("g:Campus",ns)
wall=campus.find('g:Surface[@id="aim0194"]',ns)
original_refs=[r.get("spaceIdRef") for r in wall.findall("g:AdjacentSpaceId",ns)]
wall.findall("g:AdjacentSpaceId",ns)[1].set("spaceIdRef","ROOM-404")
tree.write(tmp/"unknown.gbxml")
cli("twins.py","scan",tmp/"unknown.gbxml","--surface","aim0194","--json",tmp/"unknown.json","--csv",tmp/"unknown.csv",rc=0)
unknown=by_id(obj(tmp/"unknown.json"))["aim0194"]
room_rows=[r["room"] for r in records(tmp/"unknown.csv") if r["surface"]=="aim0194"]
print("JSON declared_only:",unknown["declared_only"],"CSV room cells:",room_rows)
# Restore model and duplicate the separator under a second ID without adding boundary evidence.
wall.findall("g:AdjacentSpaceId",ns)[1].set("spaceIdRef",original_refs[1])
dup=copy.deepcopy(wall);dup.set("id","duplicate-separator");campus.append(dup)
tree.write(tmp/"two-same.gbxml")
cli("twins.py","scan",tmp/"two-same.gbxml","--surface","duplicate-separator","--json",tmp/"duplicate.json",rc=0)
reports=by_id(obj(tmp/"duplicate.json"))
for key in ["aim0194","duplicate-separator"]:
    print(key,reports[key]["status"],reports[key]["common_m2"],reports[key]["flags"])
print("Area across duplicate records",sum(reports[k]["common_m2"] for k in ["aim0194","duplicate-separator"]))
# Input structure error is a recoverable CLI error.
(tmp/"missing.xml").write_text("<gbXML lengthUnit='Meters'><Campus/></gbXML>")
cli("twins.py","scan",tmp/"missing.xml",rc=2)
# Two closed rectangular rooms share different 99.4% pieces of a 1 m² target.
synt = ET.Element("gbXML",lengthUnit="Meters",version="6.01")
campus=ET.SubElement(synt,"Campus")
building=ET.SubElement(campus,"Building")
def polygon(parent,points):
    ring=ET.SubElement(parent,"PolyLoop")
    for xyz in points:
        p=ET.SubElement(ring,"CartesianPoint")
        for v in xyz: ET.SubElement(p,"Coordinate").text=str(v)
def add_room(label,x0,x1,y0,y1):
    space=ET.SubElement(building,"Space",id=label)
    faces=ET.SubElement(ET.SubElement(space,"ShellGeometry",unit="Meters"),"ClosedShell")
    a,b,c,d=(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)
    A,B,C,D=[(x,y,1) for x,y,z in (a,b,c,d)]
    for ring in [[a,d,c,b],[A,B,C,D],[a,b,B,A],[b,c,C,B],[c,d,D,C],[d,a,A,D]]:
        polygon(faces,ring)
add_room("L",-1,0,0,.994)
add_room("R",0,1,.006,1)
surf=ET.SubElement(campus,"Surface",id="target",surfaceType="InteriorWall")
for label in ["L","R"]: ET.SubElement(surf,"AdjacentSpaceId",spaceIdRef=label)
polygon(ET.SubElement(surf,"PlanarGeometry"),[(0,0,0),(0,1,0),(0,1,1),(0,0,1)])
input_model=tmp/"gaps.gbxml"
ET.ElementTree(synt).write(input_model)
cli("twins.py","scan",input_model,"--area-m2","0.01","--surface","target","--json",tmp/"gaps.json",rc=0,details=False)
r=by_id(obj(tmp/"gaps.json"))["target"]
print("Opposite strips, tol 0.01 m²:",r["status"],"single residuals",[round(v["residual_m2"],6) for v in r["rooms"].values()],"common residual",round(r["common_residual_m2"],6),"flags",r["flags"])
